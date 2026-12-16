"""Nghiệp vụ M4 độc lập nguồn lưu trữ. Mọi ghi đều qua unit of work."""

from collections import defaultdict
from datetime import date, timedelta
from uuid import UUID, uuid4

from app.core.security import CurrentUser

from .calculations import calculate_quote, round_vnd
from .models import (Invoice, ItemStatus, OrderStatus, PaymentMethod, ProductStat,
                     Report, RevenuePoint, ShareStat, Shift, ShiftSummary, VN_TZ, now_vn)
from .repository import BillingRepository
from .schemas import CloseShiftRequest, OpenShiftRequest, PaymentRequest, QuoteRequest
from decimal import Decimal


class BillingError(Exception):
    def __init__(self, message: str, status: int = 400):
        self.message, self.status = message, status
        super().__init__(message)


def cashier_id(user: CurrentUser) -> UUID:
    try:
        return UUID(user.ma_nv or user.user_id)
    except (ValueError, TypeError) as exc:
        raise BillingError("Tài khoản chưa có định danh nhân viên UUID hợp lệ", 403) from exc


class BillingService:
    def __init__(self, repository: BillingRepository):
        self.repository = repository

    def pending_orders(self):
        return sorted((o for o in self.repository.orders() if o.trang_thai == OrderStatus.CHO_THANH_TOAN), key=lambda o: o.mo_luc)

    def get_order(self, ma_don: UUID):
        order = self.repository.order(ma_don)
        if order is None:
            raise BillingError("Không tìm thấy đơn phục vụ", 404)
        return order

    def quote(self, ma_don: UUID, request: QuoteRequest):
        order = self.get_order(ma_don)
        if order.trang_thai != OrderStatus.CHO_THANH_TOAN:
            raise BillingError("Đơn không ở trạng thái chờ thanh toán", 409)
        try:
            return calculate_quote(order, request)
        except ValueError as exc:
            raise BillingError(str(exc)) from exc

    def active_shift(self, ma_nv: UUID):
        return next((s for s in self.repository.shifts() if s.ma_nv == ma_nv and s.ket_thuc is None), None)

    def pay(self, ma_don: UUID, request: PaymentRequest, user: CurrentUser):
        with self.repository.transaction():
            order = self.get_order(ma_don)
            if order.trang_thai == OrderStatus.DA_THANH_TOAN or any(i.ma_don == ma_don for i in self.repository.invoices()):
                raise BillingError("Đơn đã được thanh toán, không thể thanh toán trùng", 409)
            shift = self.active_shift(cashier_id(user))
            if not shift:
                raise BillingError("Bạn cần mở ca trước khi thanh toán", 409)
            if request.ma_ca_nhan is not None and request.ma_ca_nhan != shift.ma_ca:
                raise BillingError("Ca nhận đã thay đổi, vui lòng tải lại đơn", 409)
            source = order.ma_ca if order.ma_ca != shift.ma_ca else None
            if request.ma_ca_ban_giao != source or (source and not request.ma_ca_nhan):
                raise BillingError("Đơn thuộc ca khác, vui lòng tải lại và xác nhận bàn giao", 409)
            quote = self.quote(ma_don, request)
            if request.phien_ban != order.phien_ban or request.tong_du_kien != quote.tong_thanh_toan:
                raise BillingError("Đơn hoặc tạm tính đã thay đổi, vui lòng tính lại", 409)
            if request.phuong_thuc == PaymentMethod.TIEN_MAT:
                if request.tien_khach_dua is None or request.tien_khach_dua < quote.tong_thanh_toan:
                    raise BillingError("Tiền khách đưa không đủ thanh toán")
                change = request.tien_khach_dua - quote.tong_thanh_toan
            else:
                if not request.da_nhan_tien_qr:
                    raise BillingError("Cần xác nhận đã nhận tiền QR giả lập")
                if request.tien_khach_dua is not None:
                    raise BillingError("Thanh toán QR không sử dụng tiền khách đưa")
                change = 0
            invoice_id, time = uuid4(), now_vn()
            paid_order = order.model_copy(update={"ma_ca": shift.ma_ca, "trang_thai": OrderStatus.DA_THANH_TOAN, "phien_ban": order.phien_ban + 1})
            invoice = Invoice(
                ma_hoa_don=invoice_id, so_hoa_don=f"HD-{time:%Y%m%d}-{invoice_id.hex.upper()}",
                ma_don=ma_don, ma_ca=shift.ma_ca, ma_nv=shift.ma_nv, ten_thu_ngan=shift.ten_thu_ngan,
                thoi_gian=time, phuong_thuc=request.phuong_thuc, tien_khach_dua=request.tien_khach_dua,
                tien_thua=change, don=paid_order, tam_tinh=quote,
            )
            self.repository.add_invoice(invoice)
            self.repository.save_order(paid_order)
            self.repository.release_table(order.ma_ban)
            return invoice

    def get_invoice(self, ma_hoa_don: UUID):
        invoice = self.repository.invoice(ma_hoa_don)
        if not invoice:
            raise BillingError("Không tìm thấy hóa đơn", 404)
        return invoice

    @staticmethod
    def check_dates(start: date | None, end: date | None):
        if start and end and start > end:
            raise BillingError("Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc")

    def list_invoices(self, search="", start: date | None = None, end: date | None = None, method: PaymentMethod | None = None):
        self.check_dates(start, end)
        search = search.strip().casefold()
        return sorted((i for i in self.repository.invoices()
                       if i.trang_thai == "DA_THANH_TOAN"
                       and (not search or search in i.so_hoa_don.casefold() or search in i.don.so_ban.casefold())
                       and (start is None or i.thoi_gian.astimezone(VN_TZ).date() >= start)
                       and (end is None or i.thoi_gian.astimezone(VN_TZ).date() <= end)
                       and (method is None or i.phuong_thuc == method)), key=lambda i: i.thoi_gian, reverse=True)

    def shift_summary(self, shift: Shift):
        invoices = [i for i in self.repository.invoices() if i.ma_ca == shift.ma_ca and i.trang_thai == "DA_THANH_TOAN"]
        cash = sum(i.tam_tinh.tong_thanh_toan for i in invoices if i.phuong_thuc == PaymentMethod.TIEN_MAT)
        qr = sum(i.tam_tinh.tong_thanh_toan for i in invoices if i.phuong_thuc == PaymentMethod.CHUYEN_KHOAN_QR)
        expected = shift.tien_dau_ca + cash
        return ShiftSummary(
            ca=shift, so_hoa_don=len(invoices), doanh_thu=cash + qr, tien_mat=cash, chuyen_khoan=qr,
            tong_giam_gia=sum(i.tam_tinh.tien_giam for i in invoices),
            so_mon_huy=sum(item.so_luong for i in invoices for batch in i.don.cac_dot for item in batch.items if item.trang_thai in (ItemStatus.DA_HUY, ItemStatus.HET_MON)),
            tien_du_kien=expected, chenh_lech=None if shift.tien_thuc_te is None else shift.tien_thuc_te - expected,
            don_cho_thanh_toan=sum(o.ma_ca == shift.ma_ca for o in self.pending_orders()),
        )

    def current_shift(self, user: CurrentUser):
        with self.repository.transaction():
            shift = self.active_shift(cashier_id(user))
            return self.shift_summary(shift) if shift else None

    def list_shifts(self, user: CurrentUser):
        with self.repository.transaction():
            return [self.shift_summary(s) for s in sorted(self.repository.shifts(), key=lambda s: s.bat_dau, reverse=True) if s.ma_nv == cashier_id(user)]

    def open_shift(self, request: OpenShiftRequest, user: CurrentUser):
        with self.repository.transaction():
            staff = cashier_id(user)
            if self.active_shift(staff):
                raise BillingError("Bạn đã có ca đang mở", 409)
            shift = Shift(ma_ca=uuid4(), ma_nv=staff, ten_thu_ngan=user.email or str(staff), bat_dau=now_vn(), tien_dau_ca=request.tien_dau_ca)
            self.repository.save_shift(shift)
            return self.shift_summary(shift)

    def close_shift(self, ma_ca: UUID, request: CloseShiftRequest, user: CurrentUser):
        with self.repository.transaction():
            shift = self.repository.shift(ma_ca)
            if shift is None:
                raise BillingError("Không tìm thấy ca làm việc", 404)
            if shift.ma_nv != cashier_id(user):
                raise BillingError("Chỉ thu ngân sở hữu ca mới được chốt ca", 403)
            if shift.ket_thuc:
                raise BillingError("Ca đã chốt", 409)
            summary = self.shift_summary(shift)
            if summary.don_cho_thanh_toan:
                raise BillingError(f"Còn {summary.don_cho_thanh_toan} đơn chờ thanh toán thuộc ca, chưa thể chốt", 409)
            closed = shift.model_copy(update={"ket_thuc": now_vn(), "tien_thuc_te": request.tien_thuc_te, "ghi_chu": request.ghi_chu})
            self.repository.save_shift(closed)
            return self.shift_summary(closed)

    def report(self, start: date | None = None, end: date | None = None, group="ngay"):
        end = end or now_vn().date()
        start = start or end - timedelta(days=29)
        self.check_dates(start, end)
        if (end - start).days > 3660:
            raise BillingError("Khoảng báo cáo tối đa 10 năm")
        invoices = self.list_invoices(start=start, end=end)

        def point(label, rows):
            return RevenuePoint(nhan=label, so_hoa_don=len(rows),
                                truoc_giam_gia=sum(i.tam_tinh.tien_mon for i in rows),
                                sau_giam_gia=sum(i.tam_tinh.sau_giam_gia for i in rows),
                                tien_vat=sum(i.tam_tinh.tien_vat for i in rows),
                                doanh_thu=sum(i.tam_tinh.tong_thanh_toan for i in rows))

        times, shifts = defaultdict(list), defaultdict(list)
        day = start
        while day <= end:
            times[day.strftime("%Y-%m" if group == "thang" else "%Y-%m-%d")]
            day += timedelta(days=1)
        products, categories = {}, defaultdict(int)
        for invoice in invoices:
            local = invoice.thoi_gian.astimezone(VN_TZ)
            times[local.strftime("%Y-%m" if group == "thang" else "%Y-%m-%d")].append(invoice)
            shifts[str(invoice.ma_ca)].append(invoice)
            for batch in invoice.don.cac_dot:
                for item in batch.items:
                    if item.trang_thai in (ItemStatus.DA_HUY, ItemStatus.HET_MON):
                        continue
                    if item.ma_mon not in products:
                        products[item.ma_mon] = {"ma_mon": item.ma_mon, "ten_mon": item.ten_mon, "so_luong": 0, "doanh_thu": 0}
                    products[item.ma_mon]["so_luong"] += item.so_luong
                    products[item.ma_mon]["doanh_thu"] += item.thanh_tien
                    categories[item.bo_phan.value] += item.thanh_tien

        def shares(values):
            total = sum(values.values())
            return [ShareStat(nhan=label, gia_tri=value, ty_le=round(value / total * 100, 2) if total else 0) for label, value in values.items()]

        total = point("Tổng", invoices)
        product_rows = [ProductStat(**p) for p in products.values()]
        shift_lookup = {str(s.ma_ca): s for s in self.repository.shifts()}
        shift_points = []
        for key, rows in sorted(shifts.items()):
            shift = shift_lookup.get(key)
            label = f"{key[:8]} · {shift.bat_dau.astimezone(VN_TZ):%d/%m/%Y %H:%M}" if shift else key
            shift_points.append(point(label, rows))
        return Report(
            tu_ngay=start.isoformat(), den_ngay=end.isoformat(), tong_doanh_thu=total.doanh_thu,
            truoc_giam_gia=total.truoc_giam_gia, sau_giam_gia=total.sau_giam_gia, tong_vat=total.tien_vat,
            so_hoa_don=total.so_hoa_don, trung_binh_hoa_don=round_vnd(Decimal(total.doanh_thu) / len(invoices)) if invoices else 0,
            tong_giam_gia=sum(i.tam_tinh.tien_giam for i in invoices),
            theo_thoi_gian=[point(k, v) for k, v in sorted(times.items())],
            theo_ca=shift_points,
            theo_phuong_thuc=shares({m.value: sum(i.tam_tinh.tong_thanh_toan for i in invoices if i.phuong_thuc == m) for m in PaymentMethod}),
            theo_nhom_mon=shares({k: categories[k] for k in ("QUAY_BIA", "BEP_NONG")}),
            top_so_luong=sorted(product_rows, key=lambda p: (-p.so_luong, -p.doanh_thu, p.ten_mon))[:10],
            top_doanh_thu=sorted(product_rows, key=lambda p: (-p.doanh_thu, -p.so_luong, p.ten_mon))[:10],
        )
