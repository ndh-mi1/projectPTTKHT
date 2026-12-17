"""Payload M4: cấm trường thừa, tiền VND nguyên, tỷ lệ hữu hạn 0..100."""

from decimal import Decimal
from uuid import UUID
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .models import PaymentMethod

Money = Annotated[int, Field(strict=True, ge=0, le=1_000_000_000_000)]
Rate = Annotated[float, Field(strict=True, ge=0, le=100, allow_inf_nan=False)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuoteRequest(Payload):
    loai_giam_gia: Literal["SO_TIEN", "PHAN_TRAM"] = "SO_TIEN"
    gia_tri_giam: float = Field(default=0, strict=True, ge=0, le=1_000_000_000_000, allow_inf_nan=False)
    vat_phan_tram: Rate = 8

    @field_validator("gia_tri_giam", "vat_phan_tram")
    @classmethod
    def limit_precision(cls, value: float) -> float:
        # Khớp NUMERIC(...,4) trong dự thảo SQL M4.
        if Decimal(str(value)).as_tuple().exponent < -4:
            raise ValueError("Giá trị chỉ hỗ trợ tối đa 4 chữ số thập phân")
        return value

    @model_validator(mode="after")
    def validate_discount(self):
        if self.loai_giam_gia == "PHAN_TRAM" and self.gia_tri_giam > 100:
            raise ValueError("Giảm giá phần trăm phải nằm trong khoảng 0 đến 100")
        if self.loai_giam_gia == "SO_TIEN" and not float(self.gia_tri_giam).is_integer():
            raise ValueError("Giảm giá theo số tiền phải là số nguyên đồng")
        return self


class PaymentRequest(QuoteRequest):
    ma_ca_ban_giao: UUID | None = None
    ma_ca_nhan: UUID | None = None
    phuong_thuc: PaymentMethod
    tien_khach_dua: Money | None = None
    da_nhan_tien_qr: bool = Field(default=False, strict=True)
    tong_du_kien: Money
    phien_ban: int = Field(ge=1, strict=True)


class OpenShiftRequest(Payload):
    tien_dau_ca: Money


class CloseShiftRequest(Payload):
    tien_thuc_te: Money
    ghi_chu: str = Field(default="", max_length=500)
