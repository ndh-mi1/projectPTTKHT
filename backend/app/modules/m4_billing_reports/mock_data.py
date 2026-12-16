"""Seed có định danh ổn định, không random; chỉ tồn tại trong repository M4."""

from datetime import datetime, timedelta
from uuid import NAMESPACE_URL, uuid5

from .calculations import calculate_quote
from .models import (Invoice, ItemStatus, OrderItem, OrderRound, OrderStatus,
                     PaymentMethod, ServiceOrder, Shift, StationType, now_vn)
from .repository import MockBillingRepository
from .schemas import QuoteRequest


def mock_id(name: str):
    return uuid5(NAMESPACE_URL, "nhom11/m4/demo/" + name)


DEMO_CASHIER_ID = mock_id("cashier")
DEMO_CASHIER_NAME = "Thu ngân demo M4"

# Giá ở thời điểm gọi món được chụp trong OrderItem, không tra giá menu hiện tại.
MENU = (
    ("bia", "Bia hơi Hà Nội (cốc)", 15000, StationType.QUAY_BIA),
    ("nuoc", "Nước suối", 10000, StationType.QUAY_BIA),
    ("lac", "Lạc rang", 25000, StationType.BEP_NONG),
    ("nem", "Nem chua rán", 65000, StationType.BEP_NONG),
    ("bo", "Bò xào rau muống", 135000, StationType.BEP_NONG),
    ("muc", "Mực nướng", 180000, StationType.BEP_NONG),
)


def make_order(key: str, table: int, time: datetime, shift_id, multiplier: int = 1) -> ServiceOrder:
    def item(index, quantity, suffix, status=ItemStatus.DA_RA_MON):
        code, name, price, station = MENU[index]
        return OrderItem(ma_chi_tiet=mock_id(f"{key}/{suffix}"), ma_mon=mock_id(code),
                         ten_mon=name, so_luong=quantity, don_gia=price,
                         bo_phan=station, trang_thai=status)

    return ServiceOrder(
        ma_don=mock_id(key), ma_ban=mock_id(f"table/{table}"), so_ban=f"B{table:02d}",
        khu_vuc="Sân vườn" if table % 2 else "Trong nhà", so_khach=2 + multiplier,
        ma_ca=shift_id, mo_luc=time,
        cac_dot=[
            OrderRound(dot=1, thoi_gian=time, items=[item(0, 4 * multiplier, "bia1"), item(2, 1, "lac"), item(4, multiplier, "bo")]),
            OrderRound(dot=2, thoi_gian=time + timedelta(minutes=15), items=[item(0, 2 * multiplier, "bia2"), item(3, multiplier, "nem"), item(5, 1, "huy", ItemStatus.DA_HUY), item(1, 2, "nuoc")]),
        ],
    )


def create_mock_repository(clock: datetime | None = None) -> MockBillingRepository:
    now = clock or now_vn()
    shifts, orders, invoices = [], [], []

    def paid(order, shift, key, when, method, discount):
        order = order.model_copy(update={"trang_thai": OrderStatus.DA_THANH_TOAN, "phien_ban": 2})
        quote = calculate_quote(order, QuoteRequest(loai_giam_gia="PHAN_TRAM", gia_tri_giam=discount))
        invoices.append(Invoice(
            ma_hoa_don=mock_id(f"invoice/{key}"), so_hoa_don=f"HD-{when:%Y%m%d}-{key.upper()}",
            ma_don=order.ma_don, ma_ca=shift.ma_ca, ma_nv=shift.ma_nv,
            ten_thu_ngan=shift.ten_thu_ngan, thoi_gian=when, phuong_thuc=method,
            tien_khach_dua=quote.tong_thanh_toan if method == PaymentMethod.TIEN_MAT else None,
            tien_thua=0, don=order, tam_tinh=quote,
        ))
        orders.append(order)

    for day in range(30, 0, -1):
        date = (now - timedelta(days=day)).replace(hour=10, minute=0, second=0, microsecond=0)
        shift = Shift(ma_ca=mock_id(f"shift/{day}"), ma_nv=DEMO_CASHIER_ID,
                      ten_thu_ngan=DEMO_CASHIER_NAME, bat_dau=date, ket_thuc=date + timedelta(hours=12),
                      tien_dau_ca=500000)
        for n in range(3):
            key = f"d{day:02d}-{n + 1}"
            time = date + timedelta(hours=2 + n * 3)
            order = make_order(key, n + 1, time, shift.ma_ca, 1 + (day + n) % 3)
            paid(order, shift, key, time + timedelta(hours=1), PaymentMethod.TIEN_MAT if n % 2 == 0 else PaymentMethod.CHUYEN_KHOAN_QR, 5 if day % 3 == 0 else 0)
        cash = sum(i.tam_tinh.tong_thanh_toan for i in invoices if i.ma_ca == shift.ma_ca and i.phuong_thuc == PaymentMethod.TIEN_MAT)
        shifts.append(shift.model_copy(update={"tien_thuc_te": 500000 + cash + (10000 if day == 3 else 0)}))

    current = Shift(ma_ca=mock_id("shift/open"), ma_nv=DEMO_CASHIER_ID, ten_thu_ngan=DEMO_CASHIER_NAME,
                    bat_dau=now - timedelta(hours=2), tien_dau_ca=500000)
    shifts.append(current)
    for n, method in enumerate(PaymentMethod):
        order = make_order(f"today-paid-{n}", n + 4, now - timedelta(minutes=110), current.ma_ca)
        paid(order, current, f"today-{n}", now - timedelta(minutes=80 - 20 * n), method, 0)
    for n in range(3):
        orders.append(make_order(f"pending-{n}", n + 1, now - timedelta(minutes=60 - n * 10), current.ma_ca, n + 1))
    return MockBillingRepository(orders, invoices, shifts)
