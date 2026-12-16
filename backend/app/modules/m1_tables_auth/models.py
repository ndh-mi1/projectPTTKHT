"""SQLAlchemy 2.0 ORM Models cho 5 bảng Single-Writer của Module 1 (001_m1_tables_auth.sql)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import UserRole


class NhanVien(Base):
    __tablename__ = "nhan_vien"

    ma_nv: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auth_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True, nullable=True)
    ho_ten: Mapped[str] = mapped_column(String(100), nullable=False)
    ten_dang_nhap: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    vai_tro: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", create_type=False),
        nullable=False,
        default=UserRole.PHUC_VU,
    )
    so_dien_thoai: Mapped[str | None] = mapped_column(String(15), nullable=True)
    trang_thai: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class KhuVuc(Base):
    __tablename__ = "khu_vuc"
    __table_args__ = (CheckConstraint("thu_tu >= 1", name="ck_khu_vuc_thu_tu"),)

    ma_khu_vuc: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ten_khu_vuc: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    mo_ta: Mapped[str | None] = mapped_column(Text, nullable=True)
    thu_tu: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    danh_sach_ban: Mapped[list["Ban"]] = relationship("Ban", back_populates="khu_vuc")


class Ban(Base):
    __tablename__ = "ban"
    __table_args__ = (CheckConstraint("suc_chua > 0", name="ck_ban_suc_chua"),)

    ma_ban: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    so_ban: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    suc_chua: Mapped[int] = mapped_column(Integer, nullable=False)
    trang_thai: Mapped[str] = mapped_column(String(20), nullable=False, default="TRONG")
    ma_khu_vuc: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("khu_vuc.ma_khu_vuc", ondelete="RESTRICT"), nullable=False
    )
    ghi_chu: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    khu_vuc: Mapped["KhuVuc"] = relationship("KhuVuc", back_populates="danh_sach_ban")


class KhachHang(Base):
    __tablename__ = "khach_hang"

    ma_kh: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ten_kh: Mapped[str] = mapped_column(String(100), nullable=False)
    so_dien_thoai: Mapped[str] = mapped_column(String(15), unique=True, nullable=False)
    ghi_chu: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DatBan(Base):
    __tablename__ = "dat_ban"
    __table_args__ = (CheckConstraint("so_khach > 0", name="ck_dat_ban_so_khach"),)

    ma_dat_ban: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ma_ban: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ban.ma_ban", ondelete="RESTRICT"), nullable=False
    )
    ma_kh: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("khach_hang.ma_kh", ondelete="RESTRICT"), nullable=False
    )
    ma_nv: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nhan_vien.ma_nv", ondelete="SET NULL"), nullable=True
    )
    thoi_gian_den: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    so_khach: Mapped[int] = mapped_column(Integer, nullable=False)
    trang_thai: Mapped[str] = mapped_column(String(20), nullable=False, default="CHO_DEN")
    ghi_chu: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
