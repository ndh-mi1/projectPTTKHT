"""REST API M4; giữ nguyên JWT/RBAC dùng chung, không yêu cầu Supabase DB."""

from datetime import date
from functools import lru_cache
import os
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.core.security import CurrentUser, UserRole, require_roles
from .mock_data import create_mock_repository
from .models import Invoice, PaymentMethod, Quote, Report, ServiceOrder, ShiftSummary
from .schemas import CloseShiftRequest, OpenShiftRequest, PaymentRequest, QuoteRequest
from .service import BillingError, BillingService


class M4Route(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except BillingError as exc:
                return JSONResponse(status_code=exc.status, content={"detail": exc.message})
            except RequestValidationError as exc:
                labels = {
                    "ma_don": "mã đơn", "ma_ca": "mã ca", "ma_hoa_don": "mã hóa đơn",
                    "loai_giam_gia": "loại giảm giá", "gia_tri_giam": "giảm giá", "vat_phan_tram": "VAT",
                    "phuong_thuc": "phương thức thanh toán", "tien_khach_dua": "tiền khách đưa",
                    "da_nhan_tien_qr": "xác nhận nhận tiền QR", "tong_du_kien": "tổng tạm tính",
                    "phien_ban": "phiên bản đơn", "tien_dau_ca": "tiền đầu ca", "tien_thuc_te": "tiền thực đếm",
                    "ghi_chu": "ghi chú", "tu_ngay": "ngày bắt đầu", "den_ngay": "ngày kết thúc", "nhom": "nhóm thời gian",
                }
                fields = ", ".join(dict.fromkeys(labels.get(str(e["loc"][-1]), "thông tin nhập") for e in exc.errors()))
                return JSONResponse(status_code=422, content={"detail": f"Dữ liệu không hợp lệ tại: {fields}. Kiểm tra định dạng, giới hạn và giá trị nhập."})

        return handle


router = APIRouter(tags=["M4 - Thu ngân & Báo cáo doanh thu"], route_class=M4Route)
Cashier = Annotated[CurrentUser, Depends(require_roles(UserRole.THU_NGAN, UserRole.QUAN_LY))]


@lru_cache
def get_billing_service() -> BillingService:
    if os.environ.get("M4_DATA_SOURCE", "mock") != "mock":
        raise HTTPException(503, "M4 hiện chỉ có repository Mock; chưa cấu hình adapter Supabase")
    return BillingService(create_mock_repository())


Service = Annotated[BillingService, Depends(get_billing_service)]


@router.get("/billing/health")
def m4_billing_health() -> dict:
    return {"module": "m4_billing", "status": "ready", "data_source": "mock", "payment_mode": "simulated"}


@router.get("/reports/health")
def m4_reports_health() -> dict:
    return {"module": "m4_reports", "status": "ready"}


@router.get("/billing/orders", response_model=list[ServiceOrder])
def pending_orders(user: Cashier, service: Service):
    return service.pending_orders()


@router.get("/billing/settings", response_model=QuoteRequest)
def billing_settings(user: Cashier):
    return QuoteRequest()


@router.get("/billing/orders/{ma_don}", response_model=ServiceOrder)
def order_detail(ma_don: UUID, user: Cashier, service: Service):
    return service.get_order(ma_don)


@router.post("/billing/orders/{ma_don}/quote", response_model=Quote)
def quote(ma_don: UUID, body: QuoteRequest, user: Cashier, service: Service):
    return service.quote(ma_don, body)


@router.post("/billing/orders/{ma_don}/pay", response_model=Invoice, status_code=201)
def pay(ma_don: UUID, body: PaymentRequest, user: Cashier, service: Service):
    return service.pay(ma_don, body, user)


@router.get("/billing/invoices", response_model=list[Invoice])
def invoices(user: Cashier, service: Service, q: str = "", tu_ngay: date | None = None,
             den_ngay: date | None = None, phuong_thuc: PaymentMethod | None = None):
    return service.list_invoices(q, tu_ngay, den_ngay, phuong_thuc)


@router.get("/billing/invoices/{ma_hoa_don}", response_model=Invoice)
def invoice_detail(ma_hoa_don: UUID, user: Cashier, service: Service):
    return service.get_invoice(ma_hoa_don)


@router.get("/billing/shifts/current", response_model=ShiftSummary | None)
def current_shift(user: Cashier, service: Service):
    return service.current_shift(user)


@router.get("/billing/shifts", response_model=list[ShiftSummary])
def shifts(user: Cashier, service: Service):
    return service.list_shifts(user)


@router.post("/billing/shifts", response_model=ShiftSummary, status_code=201)
def open_shift(body: OpenShiftRequest, user: Cashier, service: Service):
    return service.open_shift(body, user)


@router.post("/billing/shifts/{ma_ca}/close", response_model=ShiftSummary)
def close_shift(ma_ca: UUID, body: CloseShiftRequest, user: Cashier, service: Service):
    return service.close_shift(ma_ca, body, user)


@router.get("/reports/summary", response_model=Report)
def report(user: Cashier, service: Service, tu_ngay: date | None = None,
           den_ngay: date | None = None, nhom: Literal["ngay", "thang"] = "ngay"):
    return service.report(tu_ngay, den_ngay, nhom)
