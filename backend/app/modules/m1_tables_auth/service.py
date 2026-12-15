"""
«control» M1TableAuthService — Tầng nghiệp vụ Module 1 (UC01 Auth/Staff, UC02 Khu vực & Bàn, UC03 Đặt bàn 15p).
Triển khai hợp đồng ITableAuthService để Module 2 & Module 4 gọi qua interface chuẩn.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.core.security import ROLE_DEFAULT_REDIRECT, CurrentUser, UserRole
from app.modules.m1_tables_auth.repository import LocalSQLiteM1Repository
from app.modules.m1_tables_auth.schemas import (
    AreaCreate,
    AreaResponse,
    AreaUpdate,
    ExpireOverdueResponse,
    LoginRequest,
    LoginResponse,
    ReservationCreate,
    ReservationResponse,
    ReservationStatus,
    StaffCreate,
    StaffResponse,
    StaffUpdate,
    TableCreate,
    TableResponse,
    TableStatus,
    TableUpdate,
)
from app.proxies.supabase_auth_proxy import InvalidCredentialsError, SupabaseAuthProxy

MAX_LOGIN_ATTEMPTS = 5
LOCK_MINUTES = 5
RESERVATION_CONFLICT_HOURS = 2


class M1TableAuthService:
    """«control» điều phối nghiệp vụ Phân hệ 1 & cài đặt hợp đồng ITableAuthService."""

    def __init__(
        self,
        repo: LocalSQLiteM1Repository,
        auth_proxy: SupabaseAuthProxy,
        settings: Settings | None = None,
    ) -> None:
        self._repo = repo
        self._auth_proxy = auth_proxy
        self._settings = settings or get_settings()

    # --- Helpers ánh xạ DTO ---
    @staticmethod
    def _to_staff_response(row: dict) -> StaffResponse:
        return StaffResponse(
            ma_nv=UUID(row["ma_nv"]),
            auth_user_id=UUID(row["auth_user_id"]) if row.get("auth_user_id") else None,
            ho_ten=row["ho_ten"],
            ten_dang_nhap=row["ten_dang_nhap"],
            vai_tro=UserRole(row["vai_tro"]),
            so_dien_thoai=row.get("so_dien_thoai"),
            trang_thai=bool(row["trang_thai"]),
            created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else None,
        )

    @staticmethod
    def _to_area_response(row: dict) -> AreaResponse:
        return AreaResponse(
            ma_khu_vuc=UUID(row["ma_khu_vuc"]),
            ten_khu_vuc=row["ten_khu_vuc"],
            mo_ta=row.get("mo_ta"),
            thu_tu=int(row["thu_tu"]),
            tong_ban=int(row.get("tong_ban") or 0),
            ban_trong=int(row.get("ban_trong") or 0),
        )

    @staticmethod
    def _to_table_response(row: dict) -> TableResponse:
        return TableResponse(
            ma_ban=UUID(row["ma_ban"]),
            so_ban=row["so_ban"],
            suc_chua=int(row["suc_chua"]),
            trang_thai=TableStatus(row["trang_thai"]),
            ma_khu_vuc=UUID(row["ma_khu_vuc"]),
            ten_khu_vuc=row.get("ten_khu_vuc"),
            ghi_chu=row.get("ghi_chu"),
            updated_at=datetime.fromisoformat(row["updated_at"]) if row.get("updated_at") else None,
        )

    def _to_reservation_response(self, row: dict, now: datetime | None = None) -> ReservationResponse:
        current = now or datetime.now(timezone.utc)
        arrival = datetime.fromisoformat(row["thoi_gian_den"])
        if arrival.tzinfo is None:
            arrival = arrival.replace(tzinfo=timezone.utc)
        hold_delta = timedelta(minutes=self._settings.reservation_hold_minutes)
        overdue = row["trang_thai"] == ReservationStatus.CHO_DEN.value and arrival < (current - hold_delta)
        return ReservationResponse(
            ma_dat_ban=UUID(row["ma_dat_ban"]),
            ma_ban=UUID(row["ma_ban"]),
            so_ban=row["so_ban"],
            ten_khu_vuc=row.get("ten_khu_vuc"),
            ma_kh=UUID(row["ma_kh"]),
            ten_kh=row["ten_kh"],
            so_dien_thoai=row["so_dien_thoai"],
            ma_nv=UUID(row["ma_nv"]) if row.get("ma_nv") else None,
            thoi_gian_den=arrival,
            so_khach=int(row["so_khach"]),
            trang_thai=ReservationStatus(row["trang_thai"]),
            ghi_chu=row.get("ghi_chu"),
            qua_gio_15p=overdue,
            created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else None,
        )

    # =========================================================================
    # UC01: Đăng nhập & Quản lý nhân viên
    # =========================================================================
    def login(self, payload: LoginRequest, now: datetime | None = None) -> LoginResponse:
        current = now or datetime.now(timezone.utc)
        username = payload.ten_dang_nhap.strip()
        if not username or not payload.mat_khau:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.",
            )

        staff = self._repo.get_staff_by_username(username)
        if staff is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Tên đăng nhập hoặc mật khẩu không đúng.",
            )

        if not bool(staff["trang_thai"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản đã bị vô hiệu hóa. Vui lòng liên hệ Quản lý.",
            )

        lock_until_raw = staff.get("khoa_den")
        if lock_until_raw:
            lock_until = datetime.fromisoformat(lock_until_raw)
            if lock_until.tzinfo is None:
                lock_until = lock_until.replace(tzinfo=timezone.utc)
            if current < lock_until:
                raise HTTPException(
                    status_code=status.HTTP_423_LOCKED,
                    detail=f"Tài khoản đang bị khóa tạm thời đến {lock_until.strftime('%H:%M:%S UTC')}.",
                )

        role = UserRole(staff["vai_tro"])
        email = f"{staff['ten_dang_nhap']}@biahoi.local"
        auth_user_id = staff.get("auth_user_id") or staff["ma_nv"]

        try:
            auth_res = self._auth_proxy.sign_in_with_password(
                email=email,
                password=payload.mat_khau,
                auth_user_id=auth_user_id,
                ma_nv=staff["ma_nv"],
                ten_dang_nhap=staff["ten_dang_nhap"],
                ho_ten=staff["ho_ten"],
                vai_tro=role,
            )
        except InvalidCredentialsError as exc:
            failed = int(staff.get("so_lan_sai") or 0) + 1
            if failed >= MAX_LOGIN_ATTEMPTS:
                lock_until = current + timedelta(minutes=LOCK_MINUTES)
                self._repo.update_login_attempts(staff["ma_nv"], failed, lock_until)
                raise HTTPException(
                    status_code=status.HTTP_423_LOCKED,
                    detail=f"Nhập sai {MAX_LOGIN_ATTEMPTS} lần liên tiếp. Tài khoản bị khóa {LOCK_MINUTES} phút.",
                ) from exc

            self._repo.update_login_attempts(staff["ma_nv"], failed, None)
            remaining = MAX_LOGIN_ATTEMPTS - failed
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Tên đăng nhập hoặc mật khẩu không đúng (còn {remaining} lần thử).",
            ) from exc

        if int(staff.get("so_lan_sai") or 0) > 0 or staff.get("khoa_den"):
            self._repo.update_login_attempts(staff["ma_nv"], 0, None)

        return LoginResponse(
            access_token=auth_res["access_token"],
            token_type="bearer",
            redirect_to=ROLE_DEFAULT_REDIRECT[role],
            nhan_vien=self._to_staff_response(staff),
        )

    def list_staff(self) -> list[StaffResponse]:
        return [self._to_staff_response(r) for r in self._repo.list_staff()]

    def create_staff(self, payload: StaffCreate) -> StaffResponse:
        if self._repo.get_staff_by_username(payload.ten_dang_nhap.strip()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Tên đăng nhập '{payload.ten_dang_nhap}' đã tồn tại.",
            )
        username = payload.ten_dang_nhap.strip()
        email = f"{username}@biahoi.local"
        auth_user_id = self._auth_proxy.create_auth_user(
            email=email,
            password=payload.mat_khau,
            vai_tro=payload.vai_tro,
            ten_dang_nhap=username,
            ho_ten=payload.ho_ten.strip(),
        )
        created = self._repo.create_staff(
            auth_user_id=auth_user_id,
            ho_ten=payload.ho_ten.strip(),
            ten_dang_nhap=username,
            vai_tro=payload.vai_tro,
            so_dien_thoai=payload.so_dien_thoai.strip() if payload.so_dien_thoai else None,
        )
        return self._to_staff_response(created)

    def update_staff(self, staff_id: UUID, payload: StaffUpdate, actor: CurrentUser) -> StaffResponse:
        target = self._repo.get_staff_by_id(str(staff_id))
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhân viên.")

        if payload.trang_thai is False and actor.ma_nv == str(staff_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể tự khóa tài khoản Quản lý đang đăng nhập.",
            )

        updates: dict = {}
        if payload.ho_ten is not None:
            updates["ho_ten"] = payload.ho_ten.strip()
        if payload.vai_tro is not None:
            updates["vai_tro"] = payload.vai_tro.value
        if payload.so_dien_thoai is not None:
            updates["so_dien_thoai"] = payload.so_dien_thoai.strip() or None
        if payload.trang_thai is not None:
            updates["trang_thai"] = 1 if payload.trang_thai else 0

        updated = self._repo.update_staff(str(staff_id), updates)
        return self._to_staff_response(updated)

    # =========================================================================
    # UC02: Quản lý Khu vực & Sơ đồ bàn
    # =========================================================================
    def list_areas(self) -> list[AreaResponse]:
        return [self._to_area_response(r) for r in self._repo.list_areas()]

    def create_area(self, payload: AreaCreate) -> AreaResponse:
        if self._repo.get_area_by_name(payload.ten_khu_vuc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Khu vực '{payload.ten_khu_vuc}' đã tồn tại.",
            )
        row = self._repo.create_area(
            ten_khu_vuc=payload.ten_khu_vuc,
            mo_ta=payload.mo_ta.strip() if payload.mo_ta else None,
            thu_tu=payload.thu_tu,
        )
        return self._to_area_response(row)

    def update_area(self, area_id: UUID, payload: AreaUpdate) -> AreaResponse:
        existing = self._repo.get_area(str(area_id))
        if existing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy khu vực.")

        updates: dict = {}
        if payload.ten_khu_vuc is not None:
            dup = self._repo.get_area_by_name(payload.ten_khu_vuc)
            if dup and dup["ma_khu_vuc"] != str(area_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Khu vực '{payload.ten_khu_vuc}' đã tồn tại.",
                )
            updates["ten_khu_vuc"] = payload.ten_khu_vuc.strip()
        if payload.mo_ta is not None:
            updates["mo_ta"] = payload.mo_ta.strip() or None
        if payload.thu_tu is not None:
            updates["thu_tu"] = payload.thu_tu

        row = self._repo.update_area(str(area_id), updates)
        return self._to_area_response(row)

    def delete_area(self, area_id: UUID) -> None:
        area = self._repo.get_area(str(area_id))
        if area is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy khu vực.")
        if int(area.get("tong_ban") or 0) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa khu vực vẫn còn bàn. Hãy chuyển hoặc xóa bàn trước.",
            )
        self._repo.delete_area(str(area_id))

    def list_tables(
        self, area_id: UUID | None = None, trang_thai: TableStatus | None = None
    ) -> list[TableResponse]:
        rows = self._repo.list_tables(
            ma_khu_vuc=str(area_id) if area_id else None,
            trang_thai=trang_thai,
        )
        return [self._to_table_response(r) for r in rows]

    def create_table(self, payload: TableCreate) -> TableResponse:
        if self._repo.get_area(str(payload.ma_khu_vuc)) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Khu vực không tồn tại.")
        if self._repo.get_table_by_code(payload.so_ban):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Số bàn '{payload.so_ban.upper()}' đã tồn tại.",
            )
        row = self._repo.create_table(
            so_ban=payload.so_ban,
            suc_chua=payload.suc_chua,
            ma_khu_vuc=str(payload.ma_khu_vuc),
            ghi_chu=payload.ghi_chu.strip() if payload.ghi_chu else None,
        )
        return self._to_table_response(row)

    def update_table(self, table_id: UUID, payload: TableUpdate) -> TableResponse:
        existing = self._repo.get_table(str(table_id))
        if existing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn.")

        updates: dict = {}
        if payload.so_ban is not None:
            dup = self._repo.get_table_by_code(payload.so_ban)
            if dup and dup["ma_ban"] != str(table_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Số bàn '{payload.so_ban.upper()}' đã tồn tại.",
                )
            updates["so_ban"] = payload.so_ban.strip().upper()
        if payload.suc_chua is not None:
            updates["suc_chua"] = payload.suc_chua
        if payload.ma_khu_vuc is not None:
            if self._repo.get_area(str(payload.ma_khu_vuc)) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Khu vực mới không tồn tại.")
            updates["ma_khu_vuc"] = str(payload.ma_khu_vuc)
        if payload.ghi_chu is not None:
            updates["ghi_chu"] = payload.ghi_chu.strip() or None

        return self._to_table_response(self._repo.update_table(str(table_id), updates))

    def delete_table(self, table_id: UUID) -> None:
        table = self._repo.get_table(str(table_id))
        if table is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn.")
        if table["trang_thai"] == TableStatus.DANG_PHUC_VU.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa bàn đang có khách phục vụ (DANG_PHUC_VU).",
            )
        if table["trang_thai"] == TableStatus.CHO_THANH_TOAN.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa bàn đang chờ thanh toán.",
            )
        if self._repo.find_active_reservations_for_table(str(table_id)):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa bàn đang có phiếu đặt bàn chờ đến.",
            )
        self._repo.delete_table(str(table_id))

    def update_table_status(self, table_id: UUID, new_status: TableStatus) -> TableResponse:
        if self._repo.get_table(str(table_id)) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn.")
        rows = self._repo.set_tables_status([str(table_id)], new_status)
        return self._to_table_response(rows[0])

    # --- Hợp đồng ITableAuthService (cho Module 2 & 4 gọi) ---
    async def verify_tables_available(self, table_ids: list[UUID]) -> bool:
        for tid in table_ids:
            t = self._repo.get_table(str(tid))
            if t is None or t["trang_thai"] not in {TableStatus.TRONG.value, TableStatus.DA_DAT.value}:
                return False
        return True

    async def set_table_status(self, table_ids: list[UUID], status_str: str) -> None:
        new_status = TableStatus(status_str)
        for tid in table_ids:
            if self._repo.get_table(str(tid)) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy bàn {tid}.")
        self._repo.set_tables_status([str(tid) for tid in table_ids], new_status)

    def batch_set_table_status(self, table_ids: list[UUID], new_status: TableStatus) -> list[TableResponse]:
        for tid in table_ids:
            if self._repo.get_table(str(tid)) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy bàn {tid}.")
        rows = self._repo.set_tables_status([str(tid) for tid in table_ids], new_status)
        return [self._to_table_response(r) for r in rows]

    # =========================================================================
    # UC03: Đặt bàn trước & Quy tắc giữ bàn 15 phút
    # =========================================================================
    def list_reservations(self, trang_thai: ReservationStatus | None = None) -> list[ReservationResponse]:
        now = datetime.now(timezone.utc)
        return [self._to_reservation_response(r, now=now) for r in self._repo.list_reservations(trang_thai)]

    def create_reservation(self, payload: ReservationCreate, actor: CurrentUser) -> ReservationResponse:
        table = self._repo.get_table(str(payload.ma_ban))
        if table is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn.")

        if payload.so_khach > int(table["suc_chua"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Số khách ({payload.so_khach}) vượt quá sức chứa bàn {table['so_ban']} ({table['suc_chua']} chỗ).",
            )

        arrival = payload.thoi_gian_den
        if arrival.tzinfo is None:
            arrival = arrival.replace(tzinfo=timezone.utc)

        # Kiểm tra trùng khung giờ (±2 giờ) trên cùng bàn
        existing_pending = self._repo.find_active_reservations_for_table(str(payload.ma_ban))
        conflict_window = timedelta(hours=RESERVATION_CONFLICT_HOURS)
        for item in existing_pending:
            other_time = datetime.fromisoformat(item["thoi_gian_den"])
            if other_time.tzinfo is None:
                other_time = other_time.replace(tzinfo=timezone.utc)
            if abs(arrival - other_time) < conflict_window:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Bàn {table['so_ban']} đã có lịch đặt lúc "
                        f"{other_time.strftime('%H:%M %d/%m')} trong cùng khung giờ."
                    ),
                )

        if table["trang_thai"] == TableStatus.DANG_PHUC_VU.value:
            # Cho phép đặt bàn tương lai nếu cách hiện tại >= 2h, chặn nếu đặt ngay sát giờ
            if abs(arrival - datetime.now(timezone.utc)) < conflict_window:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Bàn {table['so_ban']} đang phục vụ khách ngay lúc này.",
                )

        customer = self._repo.upsert_customer(payload.ten_kh, payload.so_dien_thoai)
        created = self._repo.create_reservation(
            ma_ban=str(payload.ma_ban),
            ma_kh=customer["ma_kh"],
            ma_nv=actor.ma_nv,
            thoi_gian_den=arrival,
            so_khach=payload.so_khach,
            ghi_chu=payload.ghi_chu.strip() if payload.ghi_chu else None,
        )
        return self._to_reservation_response(created)

    def check_in_reservation(self, reservation_id: UUID) -> ReservationResponse:
        res = self._repo.get_reservation(str(reservation_id))
        if res is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiếu đặt bàn.")
        if res["trang_thai"] != ReservationStatus.CHO_DEN.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Chỉ có thể nhận bàn cho phiếu ở trạng thái CHO_DEN (hiện tại: {res['trang_thai']}).",
            )
        updated = self._repo.update_reservation_status(str(reservation_id), ReservationStatus.DA_NHAN_BAN)
        self._repo.set_tables_status([res["ma_ban"]], TableStatus.DANG_PHUC_VU)
        return self._to_reservation_response(updated)

    def cancel_reservation(self, reservation_id: UUID) -> ReservationResponse:
        res = self._repo.get_reservation(str(reservation_id))
        if res is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiếu đặt bàn.")
        if res["trang_thai"] != ReservationStatus.CHO_DEN.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Không thể hủy phiếu ở trạng thái {res['trang_thai']}.",
            )
        updated = self._repo.update_reservation_status(str(reservation_id), ReservationStatus.DA_HUY)
        remaining_pending = self._repo.find_active_reservations_for_table(res["ma_ban"])
        table = self._repo.get_table(res["ma_ban"])
        if not remaining_pending and table and table["trang_thai"] == TableStatus.DA_DAT.value:
            self._repo.set_tables_status([res["ma_ban"]], TableStatus.TRONG)
        return self._to_reservation_response(updated)

    def expire_overdue_reservations(self, now: datetime | None = None) -> ExpireOverdueResponse:
        count = self._repo.expire_overdue_reservations(
            hold_minutes=self._settings.reservation_hold_minutes,
            now=now,
        )
        return ExpireOverdueResponse(
            so_don_qua_gio=count,
            message=f"Đã chuyển {count} phiếu đặt bàn quá {self._settings.reservation_hold_minutes} phút sang QUA_GIO.",
        )
