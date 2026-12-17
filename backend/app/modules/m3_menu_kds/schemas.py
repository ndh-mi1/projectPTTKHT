"""Pydantic DTOs và Enum cho Module 3: Thực đơn & Điều phối KDS (Gói C)."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class StationType(str, Enum):
    QUAY_BIA = "QUAY_BIA"
    BEP_NONG = "BEP_NONG"


class KdsStatus(str, Enum):
    CHO_CHE_BIEN = "CHO_CHE_BIEN"
    DANG_LAM = "DANG_LAM"
    DA_RA_MON = "DA_RA_MON"
    DA_HUY = "DA_HUY"
    HET_MON = "HET_MON"


def _require_non_blank(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Giá trị không được để trống")
    return cleaned


# --- Danh mục món ---
class CategoryCreate(BaseModel):
    ten_danh_muc: str = Field(min_length=1, max_length=80)
    tram_che_bien: StationType
    thu_tu: int = Field(default=1, ge=1)
    trang_thai: bool = True

    @field_validator("ten_danh_muc")
    @classmethod
    def validate_ten_danh_muc(cls, v: str) -> str:
        return _require_non_blank(v)


class CategoryUpdate(BaseModel):
    ten_danh_muc: str | None = Field(default=None, min_length=1, max_length=80)
    tram_che_bien: StationType | None = None
    thu_tu: int | None = Field(default=None, ge=1)
    trang_thai: bool | None = None

    @field_validator("ten_danh_muc")
    @classmethod
    def validate_ten_danh_muc(cls, v: str | None) -> str | None:
        return _require_non_blank(v) if v is not None else None


class CategoryResponse(BaseModel):
    ma_danh_muc: UUID
    ten_danh_muc: str
    tram_che_bien: StationType
    thu_tu: int
    trang_thai: bool
    created_at: datetime | None = None


# --- Món ăn / Đồ uống ---
class MenuItemCreate(BaseModel):
    ma_mon_code: str = Field(min_length=1, max_length=20)
    ten_mon: str = Field(min_length=1, max_length=120)
    ma_danh_muc: UUID
    don_vi_tinh: str = Field(min_length=1, max_length=30)
    don_gia: int = Field(gt=0, description="Giá bán > 0 (không cho phép món 0đ)")
    con_mon: bool = True
    so_luong_con_lai: int | None = Field(default=None, ge=0)
    mo_ta: str | None = None

    @field_validator("ma_mon_code", "ten_mon", "don_vi_tinh")
    @classmethod
    def validate_non_blank_fields(cls, v: str) -> str:
        return _require_non_blank(v)


class MenuItemUpdate(BaseModel):
    ten_mon: str | None = Field(default=None, min_length=1, max_length=120)
    ma_danh_muc: UUID | None = None
    don_vi_tinh: str | None = Field(default=None, min_length=1, max_length=30)
    don_gia: int | None = Field(default=None, gt=0)
    con_mon: bool | None = None
    so_luong_con_lai: int | None = Field(default=None, ge=0)
    mo_ta: str | None = None

    @field_validator("ten_mon", "don_vi_tinh")
    @classmethod
    def validate_non_blank_fields(cls, v: str | None) -> str | None:
        return _require_non_blank(v) if v is not None else None


class MenuAvailabilityPatch(BaseModel):
    con_mon: bool | None = None
    so_luong_con_lai: int | None = Field(default=None, ge=0)
    clear_stock_limit: bool = False


class MenuItemResponse(BaseModel):
    ma_mon: UUID
    ma_mon_code: str
    ten_mon: str
    ma_danh_muc: UUID
    ten_danh_muc: str
    tram_che_bien: StationType
    don_vi_tinh: str
    don_gia: int
    con_mon: bool
    so_luong_con_lai: int | None = None
    mo_ta: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


# --- Phiếu chế biến KDS ---
class KdsDispatchItemInput(BaseModel):
    ma_chi_tiet: UUID
    ma_mon: UUID
    so_ban: str = Field(min_length=1, max_length=20)
    dot_goi: int = Field(default=1, ge=1)
    so_luong: int = Field(gt=0)
    ghi_chu: str | None = None

    @field_validator("so_ban")
    @classmethod
    def validate_so_ban(cls, v: str) -> str:
        return _require_non_blank(v)


class KdsDispatchRequest(BaseModel):
    ma_don: UUID
    items: list[KdsDispatchItemInput] = Field(min_length=1)


class KdsStatusUpdateRequest(BaseModel):
    trang_thai: KdsStatus


class KdsTicketResponse(BaseModel):
    ma_phieu: UUID
    ma_don: UUID
    ma_chi_tiet: UUID
    ma_mon: UUID
    ten_mon: str
    don_vi_tinh: str
    so_ban: str
    dot_goi: int
    so_luong: int
    ghi_chu: str | None = None
    tram_che_bien: StationType
    trang_thai: KdsStatus
    mon_da_het: bool = False
    nguoi_xu_ly: UUID | None = None
    ten_nguoi_xu_ly: str | None = None
    thoi_gian_tao: datetime | None = None
    thoi_gian_cap_nhat: datetime | None = None
