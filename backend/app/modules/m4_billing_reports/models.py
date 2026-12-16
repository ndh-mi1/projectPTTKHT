"""Mô hình miền M4. Giá tiền là số nguyên đồng; thời gian có múi giờ."""

from datetime import datetime, timedelta, timezone
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, computed_field

VN_TZ = timezone(timedelta(hours=7))


def now_vn() -> datetime:
    return datetime.now(VN_TZ)


class PaymentMethod(str, Enum):
    TIEN_MAT = "TIEN_MAT"
    CHUYEN_KHOAN_QR = "CHUYEN_KHOAN_QR"


class OrderStatus(str, Enum):
    DANG_MO = "DANG_MO"
    CHO_THANH_TOAN = "CHO_THANH_TOAN"
    DA_THANH_TOAN = "DA_THANH_TOAN"
    DA_HUY = "DA_HUY"


class ItemStatus(str, Enum):
    CHO_CHE_BIEN = "CHO_CHE_BIEN"
    DANG_LAM = "DANG_LAM"
    DA_RA_MON = "DA_RA_MON"
    DA_HUY = "DA_HUY"
    HET_MON = "HET_MON"


class StationType(str, Enum):
    QUAY_BIA = "QUAY_BIA"
    BEP_NONG = "BEP_NONG"


class Snapshot(BaseModel):
    model_config = ConfigDict(frozen=True)


class OrderItem(Snapshot):
    ma_chi_tiet: UUID
    ma_mon: UUID
    ten_mon: str
    so_luong: int
    don_gia: int
    bo_phan: StationType
    trang_thai: ItemStatus = ItemStatus.DA_RA_MON

    @computed_field
    @property
    def thanh_tien(self) -> int:
        return 0 if self.trang_thai in (ItemStatus.DA_HUY, ItemStatus.HET_MON) else self.so_luong * self.don_gia


class OrderRound(Snapshot):
    dot: int
    thoi_gian: datetime
    items: list[OrderItem]


class ServiceOrder(Snapshot):
    ma_don: UUID
    ma_ban: UUID
    so_ban: str
    khu_vuc: str
    so_khach: int
    ma_ca: UUID | None = None
    trang_thai: OrderStatus = OrderStatus.CHO_THANH_TOAN
    mo_luc: datetime
    phien_ban: int = 1
    cac_dot: list[OrderRound]


class Quote(Snapshot):
    ma_don: UUID
    phien_ban: int
    tien_mon: int
    loai_giam_gia: str
    gia_tri_giam: float
    tien_giam: int
    sau_giam_gia: int
    vat_phan_tram: float
    tien_vat: int
    tong_thanh_toan: int


class Invoice(Snapshot):
    ma_hoa_don: UUID
    so_hoa_don: str
    ma_don: UUID
    ma_ca: UUID
    ma_nv: UUID
    ten_thu_ngan: str
    thoi_gian: datetime
    phuong_thuc: PaymentMethod
    trang_thai: str = "DA_THANH_TOAN"
    tien_khach_dua: int | None
    tien_thua: int
    don: ServiceOrder
    tam_tinh: Quote


class Shift(Snapshot):
    ma_ca: UUID
    ma_nv: UUID
    ten_thu_ngan: str
    bat_dau: datetime
    ket_thuc: datetime | None = None
    tien_dau_ca: int
    tien_thuc_te: int | None = None
    ghi_chu: str = ""


class ShiftSummary(Snapshot):
    ca: Shift
    so_hoa_don: int
    doanh_thu: int
    tien_mat: int
    chuyen_khoan: int
    tong_giam_gia: int
    so_mon_huy: int
    tien_du_kien: int
    chenh_lech: int | None
    don_cho_thanh_toan: int


class RevenuePoint(Snapshot):
    nhan: str
    so_hoa_don: int
    truoc_giam_gia: int
    sau_giam_gia: int
    tien_vat: int
    doanh_thu: int


class ProductStat(Snapshot):
    ma_mon: UUID
    ten_mon: str
    so_luong: int
    doanh_thu: int


class ShareStat(Snapshot):
    nhan: str
    gia_tri: int
    ty_le: float


class Report(Snapshot):
    tu_ngay: str
    den_ngay: str
    tong_doanh_thu: int
    truoc_giam_gia: int
    sau_giam_gia: int
    tong_vat: int
    so_hoa_don: int
    trung_binh_hoa_don: int
    tong_giam_gia: int
    theo_thoi_gian: list[RevenuePoint]
    theo_ca: list[RevenuePoint]
    theo_phuong_thuc: list[ShareStat]
    theo_nhom_mon: list[ShareStat]
    top_so_luong: list[ProductStat]
    top_doanh_thu: list[ProductStat]
