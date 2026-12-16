"""Pydantic v2 DTOs cho toàn bộ Module 1 (Auth, Areas, Tables, Reservations, Staff)."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.security import UserRole


class TableStatus(str, Enum):
    TRONG = "TRONG"
    DANG_PHUC_VU = "DANG_PHUC_VU"
    DA_DAT = "DA_DAT"
    CHO_THANH_TOAN = "CHO_THANH_TOAN"


class ReservationStatus(str, Enum):
    CHO_DEN = "CHO_DEN"
    DA_NHAN_BAN = "DA_NHAN_BAN"
    DA_HUY = "DA_HUY"
    QUA_GIO = "QUA_GIO"


# --- Auth (UC01) ---
class LoginRequest(BaseModel):
    ten_dang_nhap: str = Field(..., min_length=1, max_length=50)
    mat_khau: str = Field(..., min_length=1, max_length=128)


class StaffResponse(BaseModel):
    ma_nv: UUID
    auth_user_id: UUID | None = None
    ho_ten: str
    ten_dang_nhap: str
    vai_tro: UserRole
    so_dien_thoai: str | None = None
    trang_thai: bool
    created_at: datetime | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    redirect_to: str
    nhan_vien: StaffResponse


# --- Staff CRUD (UC01 — chỉ QUAN_LY) ---
class StaffCreate(BaseModel):
    ho_ten: str = Field(..., min_length=2, max_length=100)
    ten_dang_nhap: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    mat_khau: str = Field(..., min_length=6, max_length=128)
    vai_tro: UserRole = UserRole.PHUC_VU
    so_dien_thoai: str | None = Field(default=None, max_length=15)


class StaffUpdate(BaseModel):
    ho_ten: str | None = Field(default=None, min_length=2, max_length=100)
    vai_tro: UserRole | None = None
    so_dien_thoai: str | None = Field(default=None, max_length=15)
    trang_thai: bool | None = None


# --- Areas (UC02) ---
class AreaCreate(BaseModel):
    ten_khu_vuc: str = Field(..., min_length=2, max_length=80)
    mo_ta: str | None = Field(default=None, max_length=300)
    thu_tu: int = Field(default=1, ge=1)


class AreaUpdate(BaseModel):
    ten_khu_vuc: str | None = Field(default=None, min_length=2, max_length=80)
    mo_ta: str | None = Field(default=None, max_length=300)
    thu_tu: int | None = Field(default=None, ge=1)


class AreaResponse(BaseModel):
    ma_khu_vuc: UUID
    ten_khu_vuc: str
    mo_ta: str | None = None
    thu_tu: int
    tong_ban: int = 0
    ban_trong: int = 0


# --- Tables (UC02) ---
class TableCreate(BaseModel):
    so_ban: str = Field(..., min_length=1, max_length=20)
    suc_chua: int = Field(..., gt=0, le=50)
    ma_khu_vuc: UUID
    ghi_chu: str | None = Field(default=None, max_length=250)


class TableUpdate(BaseModel):
    so_ban: str | None = Field(default=None, min_length=1, max_length=20)
    suc_chua: int | None = Field(default=None, gt=0, le=50)
    ma_khu_vuc: UUID | None = None
    ghi_chu: str | None = Field(default=None, max_length=250)


class TableStatusPatch(BaseModel):
    trang_thai: TableStatus


class BatchTableStatusRequest(BaseModel):
    ban_ids: list[UUID] = Field(..., min_length=1)
    trang_thai: TableStatus


class TableResponse(BaseModel):
    ma_ban: UUID
    so_ban: str
    suc_chua: int
    trang_thai: TableStatus
    ma_khu_vuc: UUID
    ten_khu_vuc: str | None = None
    ghi_chu: str | None = None
    updated_at: datetime | None = None


# --- Reservations (UC03) ---
class ReservationCreate(BaseModel):
    ma_ban: UUID
    ten_kh: str = Field(..., min_length=2, max_length=100)
    so_dien_thoai: str = Field(..., min_length=8, max_length=15)
    thoi_gian_den: datetime
    so_khach: int = Field(..., gt=0, le=50)
    ghi_chu: str | None = Field(default=None, max_length=300)


class ReservationResponse(BaseModel):
    ma_dat_ban: UUID
    ma_ban: UUID
    so_ban: str
    ten_khu_vuc: str | None = None
    ma_kh: UUID
    ten_kh: str
    so_dien_thoai: str
    ma_nv: UUID | None = None
    thoi_gian_den: datetime
    so_khach: int
    trang_thai: ReservationStatus
    ghi_chu: str | None = None
    qua_gio_15p: bool = False
    created_at: datetime | None = None


class ExpireOverdueResponse(BaseModel):
    so_don_qua_gio: int
    message: str
