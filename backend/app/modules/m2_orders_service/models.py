"""SQLAlchemy 2.0 ORM Models cho 4 bảng Single-Writer của Module 2 (002_m2_orders_service.sql)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DonPhucVu(Base):
    """«entity» DonPhucVu — Đơn phục vụ bàn theo từng lượt khách."""

    __tablename__ = "don_phuc_vu"
    __table_args__ = (
        CheckConstraint("so_khach > 0", name="ck_don_phuc_vu_so_khach"),
        CheckConstraint("dot_hien_tai >= 0", name="ck_don_phuc_vu_dot"),
    )

    ma_don: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ma_don_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    ma_nv: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nhan_vien.ma_nv", ondelete="SET NULL"), nullable=True
    )
    ma_dat_ban: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("dat_ban.ma_dat_ban", ondelete="SET NULL"), nullable=True
    )
    so_khach: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    dot_hien_tai: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trang_thai: Mapped[str] = mapped_column(String(20), nullable=False, default="DANG_MO")
    don_goc_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="SET NULL"), nullable=True
    )
    don_gop_vao_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="SET NULL"), nullable=True
    )
    ghi_chu: Mapped[str | None] = mapped_column(Text, nullable=True)
    thoi_gian_mo: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    thoi_gian_dong: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    danh_sach_ban: Mapped[list["DonPhucVuBan"]] = relationship(
        "DonPhucVuBan", back_populates="don_phuc_vu", cascade="all, delete-orphan"
    )
    chi_tiet_mon: Mapped[list["ChiTietOrder"]] = relationship(
        "ChiTietOrder", back_populates="don_phuc_vu", cascade="all, delete-orphan"
    )


class DonPhucVuBan(Base):
    """«entity» DonPhucVuBan — Liên kết nhiều bàn vào 1 đơn phục vụ (tuân thủ QT1)."""

    __tablename__ = "don_phuc_vu_ban"

    ma_don_ban: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ma_don: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="CASCADE"), nullable=False
    )
    ma_ban: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ban.ma_ban", ondelete="RESTRICT"), nullable=False
    )
    la_ban_chinh: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dang_phuc_vu: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    thoi_gian_gan: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    thoi_gian_roi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    don_phuc_vu: Mapped["DonPhucVu"] = relationship("DonPhucVu", back_populates="danh_sach_ban")


class ChiTietOrder(Base):
    """«entity» ChiTietOrder — Chi tiết từng món gọi theo đợt (cố định đơn giá QT3)."""

    __tablename__ = "chi_tiet_order"
    __table_args__ = (
        CheckConstraint("dot_goi >= 1", name="ck_chi_tiet_order_dot_goi"),
        CheckConstraint("so_luong > 0", name="ck_chi_tiet_order_so_luong"),
        CheckConstraint("don_gia_tai_thoi_diem_goi > 0", name="ck_chi_tiet_order_don_gia"),
    )

    ma_chi_tiet: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ma_don: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="CASCADE"), nullable=False
    )
    ma_mon: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    ten_mon_snapshot: Mapped[str] = mapped_column(String(120), nullable=False)
    don_vi_tinh_snapshot: Mapped[str] = mapped_column(String(30), nullable=False, default="Phần")
    tram_che_bien: Mapped[str] = mapped_column(String(20), nullable=False)
    dot_goi: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    so_luong: Mapped[int] = mapped_column(Integer, nullable=False)
    don_gia_tai_thoi_diem_goi: Mapped[Decimal] = mapped_column(Numeric(12, 0), nullable=False)
    ghi_chu: Mapped[str | None] = mapped_column(Text, nullable=True)
    trang_thai: Mapped[str] = mapped_column(String(20), nullable=False, default="CHO_CHE_BIEN")
    nguoi_goi: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nhan_vien.ma_nv", ondelete="SET NULL"), nullable=True
    )
    nguoi_duyet_huy: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nhan_vien.ma_nv", ondelete="SET NULL"), nullable=True
    )
    ly_do_huy: Mapped[str | None] = mapped_column(Text, nullable=True)
    thoi_gian_goi: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    thoi_gian_huy: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    don_phuc_vu: Mapped["DonPhucVu"] = relationship("DonPhucVu", back_populates="chi_tiet_mon")


class LichSuBan(Base):
    """«entity» LichSuBan — Nhật ký toàn bộ biến động Mở/Chuyển/Gộp/Tách/Đóng bàn."""

    __tablename__ = "lich_su_ban"

    ma_lich_su: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loai_bien_dong: Mapped[str] = mapped_column(String(30), nullable=False)
    ma_don_nguon: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="CASCADE"), nullable=False
    )
    ma_don_dich: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("don_phuc_vu.ma_don", ondelete="SET NULL"), nullable=True
    )
    ma_ban_nguon: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ban.ma_ban", ondelete="SET NULL"), nullable=True
    )
    ma_ban_dich: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ban.ma_ban", ondelete="SET NULL"), nullable=True
    )
    nguoi_thuc_hien: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nhan_vien.ma_nv", ondelete="SET NULL"), nullable=True
    )
    chi_tiet: Mapped[str | None] = mapped_column(Text, nullable=True)
    thoi_gian: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
