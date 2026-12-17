"""Pydantic v2 DTO Schemas cho Module 2: Mở bàn, Gọi món nhiều đợt, Hủy món & Biến động bàn (Gói B)."""

from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class OrderStatus(str, Enum):
    DANG_MO = "DANG_MO"
    CHO_THANH_TOAN = "CHO_THANH_TOAN"
    DA_THANH_TOAN = "DA_THANH_TOAN"
    DA_HUY = "DA_HUY"


class KdsStatus(str, Enum):
    CHO_CHE_BIEN = "CHO_CHE_BIEN"
    DANG_LAM = "DANG_LAM"
    DA_RA_MON = "DA_RA_MON"
    DA_HUY = "DA_HUY"
    HET_MON = "HET_MON"


class StationType(str, Enum):
    QUAY_BIA = "QUAY_BIA"
    BEP_NONG = "BEP_NONG"


class TableEventType(str, Enum):
    MO_BAN = "MO_BAN"
    CHUYEN_BAN = "CHUYEN_BAN"
    GOP_BAN = "GOP_BAN"
    TACH_BAN = "TACH_BAN"
    TACH_DON = "TACH_DON"
    YEU_CAU_THANH_TOAN = "YEU_CAU_THANH_TOAN"
    DONG_DON = "DONG_DON"


# =============================================================================
# 2.1 Mở bàn & Tiếp nhận khách
# =============================================================================
class OpenOrderRequest(BaseModel):
    ma_ban_ids: list[UUID] = Field(min_length=1, description="Danh sách 1 hoặc nhiều bàn mở cùng đơn")
    so_khach: int = Field(default=2, ge=1, le=200)
    ma_dat_ban: UUID | None = None
    ghi_chu: str | None = Field(default=None, max_length=500)


# =============================================================================
# 2.2 Ghi nhận gọi món nhiều đợt
# =============================================================================
class OrderItemInput(BaseModel):
    ma_mon: UUID
    so_luong: int = Field(ge=1, le=200)
    ghi_chu: str | None = Field(default=None, max_length=300)


class AddOrderRoundRequest(BaseModel):
    items: list[OrderItemInput] = Field(min_length=1)


# =============================================================================
# 2.3 Điều chỉnh & Hủy món có kiểm soát (Manager Override)
# =============================================================================
class UpdateOrderItemRequest(BaseModel):
    so_luong: int = Field(ge=1, le=200)
    ghi_chu: str | None = Field(default=None, max_length=300)


class CancelOrderItemRequest(BaseModel):
    ly_do_huy: str = Field(min_length=2, max_length=300)
    quan_ly_ten_dang_nhap: str | None = Field(
        default=None,
        description="Bắt buộc khi nhân viên Phục vụ hủy món đang làm hoặc đã ra món (Inline Manager Override)",
    )
    quan_ly_mat_khau: str | None = Field(default=None)


class SyncItemStatusRequest(BaseModel):
    trang_thai: KdsStatus


# =============================================================================
# 2.4 Biến động bàn: Chuyển bàn / Gộp bàn / Tách bàn & Tách đơn tại chỗ
# =============================================================================
class TransferTableRequest(BaseModel):
    ma_ban_nguon: UUID
    ma_ban_dich: UUID
    ghi_chu: str | None = Field(default=None, max_length=300)


class MergeTableRequest(BaseModel):
    ma_ban_them_ids: list[UUID] = Field(
        default_factory=list,
        description="Danh sách bàn TRONG muốn ghép thêm vào đơn hiện tại",
    )
    ma_don_bi_gop: UUID | None = Field(
        default=None,
        description="Mã đơn đang mở khác muốn gộp toàn bộ món & bàn vào đơn hiện tại",
    )
    ghi_chu: str | None = Field(default=None, max_length=300)


class SplitOrderItemSpec(BaseModel):
    ma_chi_tiet: UUID
    so_luong_tach: int = Field(ge=1, le=200)


class SplitOrderRequest(BaseModel):
    kieu_tach: Literal["TACH_BAN", "TACH_DON_TAI_CHO"] = Field(
        default="TACH_DON_TAI_CHO",
        description="TACH_BAN (sang bàn đích/tách từ cụm gộp) hoặc TACH_DON_TAI_CHO (đơn con CHO_THANH_TOAN tuân thủ QT1)",
    )
    ma_ban_dich: UUID | None = Field(
        default=None,
        description="Bắt buộc khi kieu_tach = TACH_BAN (bàn TRONG đích hoặc 1 bàn đang thuộc cụm bàn gộp)",
    )
    so_khach_moi: int = Field(default=1, ge=1, le=200)
    items: list[SplitOrderItemSpec] = Field(min_length=1)
    ghi_chu: str | None = Field(default=None, max_length=300)


# =============================================================================
# Response DTOs
# =============================================================================
class MenuCatalogItemResponse(BaseModel):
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


class OrderTableResponse(BaseModel):
    ma_don_ban: UUID
    ma_ban: UUID
    so_ban: str
    ten_khu_vuc: str | None = None
    suc_chua: int
    trang_thai_ban: str
    la_ban_chinh: bool
    dang_phuc_vu: bool
    thoi_gian_gan: datetime


class OrderItemResponse(BaseModel):
    ma_chi_tiet: UUID
    ma_don: UUID
    ma_mon: UUID
    ten_mon: str
    don_vi_tinh: str
    tram_che_bien: StationType
    dot_goi: int
    so_luong: int
    don_gia_tai_thoi_diem_goi: int
    thanh_tien: int
    ghi_chu: str | None = None
    trang_thai: KdsStatus
    nguoi_goi: UUID | None = None
    nguoi_duyet_huy: UUID | None = None
    ten_nguoi_duyet_huy: str | None = None
    ly_do_huy: str | None = None
    thoi_gian_goi: datetime
    thoi_gian_huy: datetime | None = None


class OrderRoundResponse(BaseModel):
    dot_goi: int
    thoi_gian_goi: datetime
    so_luong_mon_hop_le: int
    tong_tien_dot: int
    items: list[OrderItemResponse]


class TableHistoryResponse(BaseModel):
    ma_lich_su: UUID
    loai_bien_dong: TableEventType
    ma_don_nguon: UUID
    ma_don_dich: UUID | None = None
    ma_ban_nguon: UUID | None = None
    so_ban_nguon: str | None = None
    ma_ban_dich: UUID | None = None
    so_ban_dich: str | None = None
    nguoi_thuc_hien: UUID | None = None
    ten_nguoi_thuc_hien: str | None = None
    chi_tiet: str | None = None
    thoi_gian: datetime


class OrderDetailResponse(BaseModel):
    ma_don: UUID
    ma_don_code: str
    ma_nv: UUID | None = None
    ten_nhan_vien: str | None = None
    ma_dat_ban: UUID | None = None
    so_khach: int
    dot_hien_tai: int
    trang_thai: OrderStatus
    don_goc_id: UUID | None = None
    don_gop_vao_id: UUID | None = None
    ghi_chu: str | None = None
    thoi_gian_mo: datetime
    thoi_gian_dong: datetime | None = None
    danh_sach_ban: list[OrderTableResponse]
    cac_dot_goi: list[OrderRoundResponse]
    tong_so_mon_hop_le: int
    tong_tien_tam_tinh: int
    so_mon_quay_bia: int
    so_mon_bep_nong: int
    so_mon_da_huy: int
