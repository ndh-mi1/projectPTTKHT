"""Quy tắc tiền dùng chung cho service và seed; không dùng phép tính float."""

from decimal import Decimal, ROUND_HALF_UP

from .models import Quote, ServiceOrder
from .schemas import QuoteRequest


def round_vnd(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_quote(order: ServiceOrder, request: QuoteRequest) -> Quote:
    subtotal = sum(item.thanh_tien for batch in order.cac_dot for item in batch.items)
    value = Decimal(str(request.gia_tri_giam))
    if request.loai_giam_gia == "SO_TIEN" and value > subtotal:
        raise ValueError("Giảm giá không được vượt quá tiền món")
    discount = round_vnd(Decimal(subtotal) * value / 100) if request.loai_giam_gia == "PHAN_TRAM" else int(value)
    net = subtotal - discount
    vat = round_vnd(Decimal(net) * Decimal(str(request.vat_phan_tram)) / 100)
    return Quote(
        ma_don=order.ma_don, phien_ban=order.phien_ban, tien_mon=subtotal,
        loai_giam_gia=request.loai_giam_gia, gia_tri_giam=request.gia_tri_giam,
        tien_giam=discount, sau_giam_gia=net, vat_phan_tram=request.vat_phan_tram,
        tien_vat=vat, tong_thanh_toan=net + vat,
    )
