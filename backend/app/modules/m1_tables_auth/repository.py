"""
Tầng Repository (Persistency Mechanism) cho 5 bảng Module 1:
nhan_vien, khu_vuc, ban, khach_hang, dat_ban.
Cài đặt LocalSQLiteM1Repository đồng bộ cấu trúc 001_m1_tables_auth.sql, tự động seed dữ liệu
mẫu nhà hàng bia hơi và đảm bảo đóng connection đúng cách trên Windows.
"""

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator

from app.core.security import UserRole
from app.modules.m1_tables_auth.schemas import ReservationStatus, TableStatus
from app.proxies.supabase_auth_proxy import hash_password_pbkdf2


class LocalSQLiteM1Repository:
    """Repository SQLite cho Module 1 (dùng chạy demo local & pytest độc lập)."""

    def __init__(self, db_path: str = "bia_hoi_m1_local.db") -> None:
        self.db_path = db_path
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS auth_users_local (
                    id             TEXT PRIMARY KEY,
                    email          TEXT NOT NULL UNIQUE,
                    encrypted_pass TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS nhan_vien (
                    ma_nv          TEXT PRIMARY KEY,
                    auth_user_id   TEXT UNIQUE REFERENCES auth_users_local(id) ON DELETE SET NULL,
                    ho_ten         TEXT NOT NULL,
                    ten_dang_nhap  TEXT NOT NULL UNIQUE,
                    vai_tro        TEXT NOT NULL CHECK (
                        vai_tro IN ('PHUC_VU', 'BEP_QUAY_BIA', 'THU_NGAN', 'QUAN_LY')
                    ),
                    so_dien_thoai  TEXT,
                    trang_thai     INTEGER NOT NULL DEFAULT 1,
                    so_lan_sai     INTEGER NOT NULL DEFAULT 0,
                    khoa_den       TEXT NULL,
                    created_at     TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS khu_vuc (
                    ma_khu_vuc     TEXT PRIMARY KEY,
                    ten_khu_vuc    TEXT NOT NULL UNIQUE,
                    mo_ta          TEXT,
                    thu_tu         INTEGER NOT NULL DEFAULT 1 CHECK (thu_tu >= 1),
                    created_at     TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ban (
                    ma_ban         TEXT PRIMARY KEY,
                    so_ban         TEXT NOT NULL UNIQUE,
                    suc_chua       INTEGER NOT NULL CHECK (suc_chua > 0),
                    trang_thai     TEXT NOT NULL DEFAULT 'TRONG' CHECK (
                        trang_thai IN ('TRONG', 'DANG_PHUC_VU', 'DA_DAT', 'CHO_THANH_TOAN')
                    ),
                    ma_khu_vuc     TEXT NOT NULL REFERENCES khu_vuc(ma_khu_vuc) ON DELETE RESTRICT,
                    ghi_chu        TEXT,
                    updated_at     TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS khach_hang (
                    ma_kh          TEXT PRIMARY KEY,
                    ten_kh         TEXT NOT NULL,
                    so_dien_thoai  TEXT NOT NULL UNIQUE,
                    ghi_chu        TEXT,
                    created_at     TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS dat_ban (
                    ma_dat_ban     TEXT PRIMARY KEY,
                    ma_ban         TEXT NOT NULL REFERENCES ban(ma_ban) ON DELETE RESTRICT,
                    ma_kh          TEXT NOT NULL REFERENCES khach_hang(ma_kh) ON DELETE RESTRICT,
                    ma_nv          TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    thoi_gian_den  TEXT NOT NULL,
                    so_khach       INTEGER NOT NULL CHECK (so_khach > 0),
                    trang_thai     TEXT NOT NULL DEFAULT 'CHO_DEN' CHECK (
                        trang_thai IN ('CHO_DEN', 'DA_NHAN_BAN', 'DA_HUY', 'QUA_GIO')
                    ),
                    ghi_chu        TEXT,
                    created_at     TEXT NOT NULL,
                    updated_at     TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_ban_khu_vuc_trang_thai ON ban(ma_khu_vuc, trang_thai);
                CREATE INDEX IF NOT EXISTS idx_dat_ban_thoi_gian ON dat_ban(thoi_gian_den, trang_thai);
                CREATE INDEX IF NOT EXISTS idx_dat_ban_ma_ban ON dat_ban(ma_ban, trang_thai);
                """
            )
            self._seed_demo_data(conn)

    def _seed_demo_data(self, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT COUNT(*) FROM nhan_vien").fetchone()[0] > 0:
            return
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        pw_hash = hash_password_pbkdf2("123456")

        staff_rows = [
            ("11111111-1111-1111-1111-111111111101", "aaaa1111-1111-1111-1111-111111111101", "Nguyễn Đình Huy", "quanly01", "QUAN_LY", "0901000001", 1),
            ("11111111-1111-1111-1111-111111111102", "aaaa1111-1111-1111-1111-111111111102", "Nguyễn Công Huy", "phucvu01", "PHUC_VU", "0901000002", 1),
            ("11111111-1111-1111-1111-111111111103", "aaaa1111-1111-1111-1111-111111111103", "Nguyễn Hoàng Long", "bep01", "BEP_QUAY_BIA", "0901000003", 1),
            ("11111111-1111-1111-1111-111111111104", "aaaa1111-1111-1111-1111-111111111104", "Hoàng Quốc Việt", "thungan01", "THU_NGAN", "0901000004", 1),
            ("11111111-1111-1111-1111-111111111105", "aaaa1111-1111-1111-1111-111111111105", "Trần Văn Khóa", "nghiviec01", "PHUC_VU", "0901000005", 0),
        ]
        for ma_nv, auth_id, ho_ten, username, role, phone, active in staff_rows:
            conn.execute(
                "INSERT INTO auth_users_local (id, email, encrypted_pass) VALUES (?, ?, ?)",
                (auth_id, f"{username}@biahoi.local", pw_hash),
            )
            conn.execute(
                """
                INSERT INTO nhan_vien (ma_nv, auth_user_id, ho_ten, ten_dang_nhap, vai_tro, so_dien_thoai, trang_thai, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ma_nv, auth_id, ho_ten, username, role, phone, active, now_iso),
            )

        areas = [
            ("22222222-2222-2222-2222-222222222201", "Sân vườn", "Khu vực thoáng mát ngoài trời, gần quầy rót bia hơi", 1),
            ("22222222-2222-2222-2222-222222222202", "Trong nhà", "Phòng điều hòa tầng 1, thuận tiện tránh mưa gió", 2),
            ("22222222-2222-2222-2222-222222222203", "Phòng VIP", "Phòng riêng yên tĩnh cho nhóm khách đặt tiệc, tiếp khách", 3),
        ]
        for ma_kv, ten_kv, mo_ta, thu_tu in areas:
            conn.execute(
                "INSERT INTO khu_vuc (ma_khu_vuc, ten_khu_vuc, mo_ta, thu_tu, created_at) VALUES (?, ?, ?, ?, ?)",
                (ma_kv, ten_kv, mo_ta, thu_tu, now_iso),
            )

        sv, tn, vip = areas[0][0], areas[1][0], areas[2][0]
        tables = [
            ("33333333-3333-3333-3333-333333333301", "SV01", 4, "DANG_PHUC_VU", sv, "Gần quầy bia"),
            ("33333333-3333-3333-3333-333333333302", "SV02", 4, "TRONG", sv, None),
            ("33333333-3333-3333-3333-333333333303", "SV03", 6, "DA_DAT", sv, "Khách quen anh Minh"),
            ("33333333-3333-3333-3333-333333333304", "SV04", 6, "CHO_THANH_TOAN", sv, None),
            ("33333333-3333-3333-3333-333333333305", "SV05", 6, "TRONG", sv, None),
            ("33333333-3333-3333-3333-333333333306", "TN01", 4, "TRONG", tn, "Gần cửa sổ"),
            ("33333333-3333-3333-3333-333333333307", "TN02", 4, "DANG_PHUC_VU", tn, None),
            ("33333333-3333-3333-3333-333333333308", "TN03", 6, "TRONG", tn, None),
            ("33333333-3333-3333-3333-333333333309", "TN04", 8, "TRONG", tn, "Ghép đôi được"),
            ("33333333-3333-3333-3333-333333333310", "TN05", 8, "DA_DAT", tn, "Đoàn công ty đặt"),
            ("33333333-3333-3333-3333-333333333311", "VIP01", 10, "TRONG", vip, "Có TV"),
            ("33333333-3333-3333-3333-333333333312", "VIP02", 12, "TRONG", vip, "Phòng lớn"),
        ]
        for ma_ban, so_ban, suc_chua, tt, ma_kv, ghi_chu in tables:
            conn.execute(
                """
                INSERT INTO ban (ma_ban, so_ban, suc_chua, trang_thai, ma_khu_vuc, ghi_chu, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (ma_ban, so_ban, suc_chua, tt, ma_kv, ghi_chu, now_iso),
            )

        customers = [
            ("44444444-4444-4444-4444-444444444401", "Anh Minh (Công ty Xây dựng)", "0912345678", "Hay ngồi sân vườn"),
            ("44444444-4444-4444-4444-444444444402", "Chị Lan (Đặt bàn trưa/tối)", "0987654321", "Ưu tiên trong nhà"),
        ]
        for ma_kh, ten_kh, sdt, gc in customers:
            conn.execute(
                "INSERT INTO khach_hang (ma_kh, ten_kh, so_dien_thoai, ghi_chu, created_at) VALUES (?, ?, ?, ?, ?)",
                (ma_kh, ten_kh, sdt, gc, now_iso),
            )

        # 1 phiếu sắp tới (+45p trên TN05) và 1 phiếu đã quá 20p (-20p trên SV03) để test quét 15p
        reservations = [
            (
                "55555555-5555-5555-5555-555555555501",
                "33333333-3333-3333-3333-333333333310",
                customers[1][0],
                staff_rows[1][0],
                (now + timedelta(minutes=45)).isoformat(),
                6,
                "CHO_DEN",
                "Chuẩn bị trước 1 bình bia 3L",
            ),
            (
                "55555555-5555-5555-5555-555555555502",
                "33333333-3333-3333-3333-333333333303",
                customers[0][0],
                staff_rows[1][0],
                (now - timedelta(minutes=20)).isoformat(),
                5,
                "CHO_DEN",
                "Khách hẹn 20 phút trước chưa tới",
            ),
        ]
        for ma_db, ma_ban, ma_kh, ma_nv, tg_den, so_khach, tt, gc in reservations:
            conn.execute(
                """
                INSERT INTO dat_ban (ma_dat_ban, ma_ban, ma_kh, ma_nv, thoi_gian_den, so_khach, trang_thai, ghi_chu, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ma_db, ma_ban, ma_kh, ma_nv, tg_den, so_khach, tt, gc, now_iso, now_iso),
            )

    # --- Auth Local Password Storage ---
    def get_local_password_hash(self, auth_user_id: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT encrypted_pass FROM auth_users_local WHERE id = ?",
                (auth_user_id,),
            ).fetchone()
            return str(row["encrypted_pass"]) if row else None

    def save_local_auth_user(self, auth_user_id: str, email: str, password_hash: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO auth_users_local (id, email, encrypted_pass) VALUES (?, ?, ?)",
                (auth_user_id, email, password_hash),
            )

    # --- Staff ---
    def get_staff_by_username(self, ten_dang_nhap: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM nhan_vien WHERE ten_dang_nhap = ?",
                (ten_dang_nhap,),
            ).fetchone()
            return dict(row) if row else None

    def get_staff_by_id(self, ma_nv: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM nhan_vien WHERE ma_nv = ?", (ma_nv,)).fetchone()
            return dict(row) if row else None

    def list_staff(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM nhan_vien ORDER BY created_at, ten_dang_nhap").fetchall()
            return [dict(r) for r in rows]

    def create_staff(
        self,
        *,
        auth_user_id: str,
        ho_ten: str,
        ten_dang_nhap: str,
        vai_tro: UserRole,
        so_dien_thoai: str | None,
    ) -> dict:
        ma_nv = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO nhan_vien (ma_nv, auth_user_id, ho_ten, ten_dang_nhap, vai_tro, so_dien_thoai, trang_thai, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (ma_nv, auth_user_id, ho_ten, ten_dang_nhap, vai_tro.value, so_dien_thoai, now_iso),
            )
            row = conn.execute("SELECT * FROM nhan_vien WHERE ma_nv = ?", (ma_nv,)).fetchone()
            return dict(row)

    def update_staff(self, ma_nv: str, fields: dict) -> dict | None:
        if not fields:
            return self.get_staff_by_id(ma_nv)
        sets = ", ".join(f"{k} = ?" for k in fields)
        vals = list(fields.values()) + [ma_nv]
        with self._connect() as conn:
            conn.execute(f"UPDATE nhan_vien SET {sets} WHERE ma_nv = ?", vals)
            row = conn.execute("SELECT * FROM nhan_vien WHERE ma_nv = ?", (ma_nv,)).fetchone()
            return dict(row) if row else None

    def update_login_attempts(self, ma_nv: str, so_lan_sai: int, khoa_den: datetime | None) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE nhan_vien SET so_lan_sai = ?, khoa_den = ? WHERE ma_nv = ?",
                (so_lan_sai, khoa_den.isoformat() if khoa_den else None, ma_nv),
            )

    # --- Areas ---
    def list_areas(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    kv.ma_khu_vuc, kv.ten_khu_vuc, kv.mo_ta, kv.thu_tu,
                    COUNT(b.ma_ban) AS tong_ban,
                    SUM(CASE WHEN b.trang_thai = 'TRONG' THEN 1 ELSE 0 END) AS ban_trong
                FROM khu_vuc kv
                LEFT JOIN ban b ON b.ma_khu_vuc = kv.ma_khu_vuc
                GROUP BY kv.ma_khu_vuc
                ORDER BY kv.thu_tu ASC, kv.ten_khu_vuc ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_area(self, ma_khu_vuc: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    kv.ma_khu_vuc, kv.ten_khu_vuc, kv.mo_ta, kv.thu_tu,
                    COUNT(b.ma_ban) AS tong_ban,
                    SUM(CASE WHEN b.trang_thai = 'TRONG' THEN 1 ELSE 0 END) AS ban_trong
                FROM khu_vuc kv
                LEFT JOIN ban b ON b.ma_khu_vuc = kv.ma_khu_vuc
                WHERE kv.ma_khu_vuc = ?
                GROUP BY kv.ma_khu_vuc
                """,
                (ma_khu_vuc,),
            ).fetchone()
            return dict(row) if row else None

    def get_area_by_name(self, ten_khu_vuc: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM khu_vuc WHERE LOWER(ten_khu_vuc) = LOWER(?)",
                (ten_khu_vuc.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def create_area(self, *, ten_khu_vuc: str, mo_ta: str | None, thu_tu: int) -> dict:
        ma_kv = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO khu_vuc (ma_khu_vuc, ten_khu_vuc, mo_ta, thu_tu, created_at) VALUES (?, ?, ?, ?, ?)",
                (ma_kv, ten_khu_vuc.strip(), mo_ta, thu_tu, now_iso),
            )
        return self.get_area(ma_kv)

    def update_area(self, ma_khu_vuc: str, fields: dict) -> dict | None:
        if fields:
            sets = ", ".join(f"{k} = ?" for k in fields)
            with self._connect() as conn:
                conn.execute(f"UPDATE khu_vuc SET {sets} WHERE ma_khu_vuc = ?", list(fields.values()) + [ma_khu_vuc])
        return self.get_area(ma_khu_vuc)

    def delete_area(self, ma_khu_vuc: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM khu_vuc WHERE ma_khu_vuc = ?", (ma_khu_vuc,))

    # --- Tables ---
    def list_tables(self, ma_khu_vuc: str | None = None, trang_thai: TableStatus | None = None) -> list[dict]:
        query = """
            SELECT b.*, kv.ten_khu_vuc
            FROM ban b
            JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
            WHERE 1=1
        """
        params: list[str] = []
        if ma_khu_vuc:
            query += " AND b.ma_khu_vuc = ?"
            params.append(ma_khu_vuc)
        if trang_thai:
            query += " AND b.trang_thai = ?"
            params.append(trang_thai.value)
        query += " ORDER BY kv.thu_tu ASC, b.so_ban ASC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def get_table(self, ma_ban: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT b.*, kv.ten_khu_vuc
                FROM ban b
                JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
                WHERE b.ma_ban = ?
                """,
                (ma_ban,),
            ).fetchone()
            return dict(row) if row else None

    def get_table_by_code(self, so_ban: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM ban WHERE LOWER(so_ban) = LOWER(?)", (so_ban.strip(),)).fetchone()
            return dict(row) if row else None

    def create_table(self, *, so_ban: str, suc_chua: int, ma_khu_vuc: str, ghi_chu: str | None) -> dict:
        ma_ban = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ban (ma_ban, so_ban, suc_chua, trang_thai, ma_khu_vuc, ghi_chu, updated_at)
                VALUES (?, ?, ?, 'TRONG', ?, ?, ?)
                """,
                (ma_ban, so_ban.strip().upper(), suc_chua, ma_khu_vuc, ghi_chu, now_iso),
            )
        return self.get_table(ma_ban)

    def update_table(self, ma_ban: str, fields: dict) -> dict | None:
        if fields:
            fields = {**fields, "updated_at": datetime.now(timezone.utc).isoformat()}
            sets = ", ".join(f"{k} = ?" for k in fields)
            with self._connect() as conn:
                conn.execute(f"UPDATE ban SET {sets} WHERE ma_ban = ?", list(fields.values()) + [ma_ban])
        return self.get_table(ma_ban)

    def delete_table(self, ma_ban: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM ban WHERE ma_ban = ?", (ma_ban,))

    def set_tables_status(self, ban_ids: list[str], status: TableStatus) -> list[dict]:
        now_iso = datetime.now(timezone.utc).isoformat()
        placeholders = ",".join("?" for _ in ban_ids)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE ban SET trang_thai = ?, updated_at = ? WHERE ma_ban IN ({placeholders})",
                [status.value, now_iso, *ban_ids],
            )
            rows = conn.execute(
                f"""
                SELECT b.*, kv.ten_khu_vuc
                FROM ban b
                JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
                WHERE b.ma_ban IN ({placeholders})
                """,
                ban_ids,
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Customers & Reservations ---
    def upsert_customer(self, ten_kh: str, so_dien_thoai: str) -> dict:
        phone = so_dien_thoai.strip()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM khach_hang WHERE so_dien_thoai = ?", (phone,)).fetchone()
            if row:
                if ten_kh.strip() and ten_kh.strip() != row["ten_kh"]:
                    conn.execute("UPDATE khach_hang SET ten_kh = ? WHERE ma_kh = ?", (ten_kh.strip(), row["ma_kh"]))
                    row = conn.execute("SELECT * FROM khach_hang WHERE ma_kh = ?", (row["ma_kh"],)).fetchone()
                return dict(row)
            ma_kh = str(uuid.uuid4())
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO khach_hang (ma_kh, ten_kh, so_dien_thoai, created_at) VALUES (?, ?, ?, ?)",
                (ma_kh, ten_kh.strip(), phone, now_iso),
            )
            return dict(conn.execute("SELECT * FROM khach_hang WHERE ma_kh = ?", (ma_kh,)).fetchone())

    def list_reservations(self, trang_thai: ReservationStatus | None = None) -> list[dict]:
        query = """
            SELECT
                db.*,
                b.so_ban,
                kv.ten_khu_vuc,
                kh.ten_kh,
                kh.so_dien_thoai
            FROM dat_ban db
            JOIN ban b ON b.ma_ban = db.ma_ban
            JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
            JOIN khach_hang kh ON kh.ma_kh = db.ma_kh
            WHERE 1=1
        """
        params: list[str] = []
        if trang_thai:
            query += " AND db.trang_thai = ?"
            params.append(trang_thai.value)
        query += " ORDER BY db.thoi_gian_den ASC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def get_reservation(self, ma_dat_ban: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    db.*,
                    b.so_ban,
                    kv.ten_khu_vuc,
                    kh.ten_kh,
                    kh.so_dien_thoai
                FROM dat_ban db
                JOIN ban b ON b.ma_ban = db.ma_ban
                JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
                JOIN khach_hang kh ON kh.ma_kh = db.ma_kh
                WHERE db.ma_dat_ban = ?
                """,
                (ma_dat_ban,),
            ).fetchone()
            return dict(row) if row else None

    def find_active_reservations_for_table(self, ma_ban: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM dat_ban WHERE ma_ban = ? AND trang_thai = 'CHO_DEN'",
                (ma_ban,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_reservation(
        self,
        *,
        ma_ban: str,
        ma_kh: str,
        ma_nv: str | None,
        thoi_gian_den: datetime,
        so_khach: int,
        ghi_chu: str | None,
    ) -> dict:
        ma_db = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO dat_ban (ma_dat_ban, ma_ban, ma_kh, ma_nv, thoi_gian_den, so_khach, trang_thai, ghi_chu, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'CHO_DEN', ?, ?, ?)
                """,
                (ma_db, ma_ban, ma_kh, ma_nv, thoi_gian_den.isoformat(), so_khach, ghi_chu, now_iso, now_iso),
            )
            conn.execute(
                "UPDATE ban SET trang_thai = 'DA_DAT', updated_at = ? WHERE ma_ban = ? AND trang_thai = 'TRONG'",
                (now_iso, ma_ban),
            )
        return self.get_reservation(ma_db)

    def update_reservation_status(self, ma_dat_ban: str, trang_thai: ReservationStatus) -> dict | None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE dat_ban SET trang_thai = ?, updated_at = ? WHERE ma_dat_ban = ?",
                (trang_thai.value, now_iso, ma_dat_ban),
            )
        return self.get_reservation(ma_dat_ban)

    def expire_overdue_reservations(self, *, hold_minutes: int = 15, now: datetime | None = None) -> int:
        current = now or datetime.now(timezone.utc)
        cutoff = current - timedelta(minutes=hold_minutes)
        now_iso = current.isoformat()
        expired_count = 0
        with self._connect() as conn:
            pending = conn.execute(
                "SELECT ma_dat_ban, ma_ban, thoi_gian_den FROM dat_ban WHERE trang_thai = 'CHO_DEN'"
            ).fetchall()
            for row in pending:
                arrival = datetime.fromisoformat(row["thoi_gian_den"])
                if arrival.tzinfo is None:
                    arrival = arrival.replace(tzinfo=timezone.utc)
                if arrival < cutoff:
                    conn.execute(
                        "UPDATE dat_ban SET trang_thai = 'QUA_GIO', updated_at = ? WHERE ma_dat_ban = ?",
                        (now_iso, row["ma_dat_ban"]),
                    )
                    conn.execute(
                        """
                        UPDATE ban SET trang_thai = 'TRONG', updated_at = ?
                        WHERE ma_ban = ?
                          AND trang_thai = 'DA_DAT'
                          AND NOT EXISTS (
                              SELECT 1 FROM dat_ban d2
                              WHERE d2.ma_ban = ban.ma_ban
                                AND d2.trang_thai = 'CHO_DEN'
                          )
                        """,
                        (now_iso, row["ma_ban"]),
                    )
                    expired_count += 1
        return expired_count


class SupabaseM1Repository:
    """Repository kết nối Supabase Cloud (PostgreSQL + RPC + Auth Admin) cho Module 1."""

    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        from supabase import create_client

        self._client = create_client(supabase_url, service_role_key)
        self._login_attempts: dict[str, tuple[int, datetime | None]] = {}

    # --- Staff ---
    def _attach_attempts(self, row: dict | None) -> dict | None:
        if row is None:
            return None
        attempts, lock_until = self._login_attempts.get(row["ma_nv"], (0, None))
        return {
            **row,
            "so_lan_sai": attempts,
            "khoa_den": lock_until.isoformat() if lock_until else None,
        }

    def get_staff_by_username(self, ten_dang_nhap: str) -> dict | None:
        res = (
            self._client.table("nhan_vien")
            .select("*")
            .eq("ten_dang_nhap", ten_dang_nhap)
            .limit(1)
            .execute()
        )
        return self._attach_attempts(res.data[0]) if res.data else None

    def get_staff_by_id(self, ma_nv: str) -> dict | None:
        res = (
            self._client.table("nhan_vien")
            .select("*")
            .eq("ma_nv", ma_nv)
            .limit(1)
            .execute()
        )
        return self._attach_attempts(res.data[0]) if res.data else None

    def list_staff(self) -> list[dict]:
        res = self._client.table("nhan_vien").select("*").order("created_at").execute()
        return res.data or []

    def create_staff(
        self,
        *,
        auth_user_id: str,
        ho_ten: str,
        ten_dang_nhap: str,
        vai_tro: UserRole,
        so_dien_thoai: str | None,
        ma_nv: str | None = None,
    ) -> dict:
        payload = {
            "auth_user_id": auth_user_id,
            "ho_ten": ho_ten,
            "ten_dang_nhap": ten_dang_nhap,
            "vai_tro": vai_tro.value,
            "so_dien_thoai": so_dien_thoai,
            "trang_thai": True,
        }
        if ma_nv:
            payload["ma_nv"] = ma_nv
        res = self._client.table("nhan_vien").insert(payload).execute()
        return res.data[0]

    def update_staff(self, ma_nv: str, fields: dict) -> dict | None:
        if not fields:
            return self.get_staff_by_id(ma_nv)
        clean = dict(fields)
        if "trang_thai" in clean:
            clean["trang_thai"] = bool(clean["trang_thai"])
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        res = self._client.table("nhan_vien").update(clean).eq("ma_nv", ma_nv).execute()
        return res.data[0] if res.data else None

    def update_login_attempts(self, ma_nv: str, so_lan_sai: int, khoa_den: datetime | None) -> None:
        self._login_attempts[ma_nv] = (so_lan_sai, khoa_den)

    # --- Areas ---
    def list_areas(self) -> list[dict]:
        areas = self._client.table("khu_vuc").select("*").order("thu_tu").execute().data or []
        tables = self._client.table("ban").select("ma_khu_vuc,trang_thai").execute().data or []
        counts: dict[str, tuple[int, int]] = {}
        for t in tables:
            kv_id = t["ma_khu_vuc"]
            total, empty = counts.get(kv_id, (0, 0))
            counts[kv_id] = (total + 1, empty + (1 if t["trang_thai"] == "TRONG" else 0))
        return [
            {
                **a,
                "tong_ban": counts.get(a["ma_khu_vuc"], (0, 0))[0],
                "ban_trong": counts.get(a["ma_khu_vuc"], (0, 0))[1],
            }
            for a in areas
        ]

    def get_area(self, ma_khu_vuc: str) -> dict | None:
        res = self._client.table("khu_vuc").select("*").eq("ma_khu_vuc", ma_khu_vuc).limit(1).execute()
        if not res.data:
            return None
        tables = (
            self._client.table("ban")
            .select("trang_thai")
            .eq("ma_khu_vuc", ma_khu_vuc)
            .execute()
            .data
            or []
        )
        return {
            **res.data[0],
            "tong_ban": len(tables),
            "ban_trong": sum(1 for t in tables if t["trang_thai"] == "TRONG"),
        }

    def get_area_by_name(self, ten_khu_vuc: str) -> dict | None:
        res = (
            self._client.table("khu_vuc")
            .select("*")
            .ilike("ten_khu_vuc", ten_khu_vuc.strip())
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def create_area(self, *, ten_khu_vuc: str, mo_ta: str | None, thu_tu: int) -> dict:
        res = (
            self._client.table("khu_vuc")
            .insert({"ten_khu_vuc": ten_khu_vuc.strip(), "mo_ta": mo_ta, "thu_tu": thu_tu})
            .execute()
        )
        return self.get_area(res.data[0]["ma_khu_vuc"])

    def update_area(self, ma_khu_vuc: str, fields: dict) -> dict | None:
        if fields:
            self._client.table("khu_vuc").update(fields).eq("ma_khu_vuc", ma_khu_vuc).execute()
        return self.get_area(ma_khu_vuc)

    def delete_area(self, ma_khu_vuc: str) -> None:
        self._client.table("khu_vuc").delete().eq("ma_khu_vuc", ma_khu_vuc).execute()

    # --- Tables ---
    def _area_map(self) -> dict[str, tuple[str, int]]:
        rows = self._client.table("khu_vuc").select("ma_khu_vuc,ten_khu_vuc,thu_tu").execute().data or []
        return {r["ma_khu_vuc"]: (r["ten_khu_vuc"], int(r["thu_tu"])) for r in rows}

    def list_tables(self, ma_khu_vuc: str | None = None, trang_thai: TableStatus | None = None) -> list[dict]:
        q = self._client.table("ban").select("*")
        if ma_khu_vuc:
            q = q.eq("ma_khu_vuc", ma_khu_vuc)
        if trang_thai:
            q = q.eq("trang_thai", trang_thai.value)
        rows = q.order("so_ban").execute().data or []
        amap = self._area_map()
        enriched = [{**r, "ten_khu_vuc": amap.get(r["ma_khu_vuc"], (None, 99))[0]} for r in rows]
        enriched.sort(key=lambda r: (amap.get(r["ma_khu_vuc"], ("", 99))[1], r["so_ban"]))
        return enriched

    def get_table(self, ma_ban: str) -> dict | None:
        res = self._client.table("ban").select("*").eq("ma_ban", ma_ban).limit(1).execute()
        if not res.data:
            return None
        row = res.data[0]
        amap = self._area_map()
        return {**row, "ten_khu_vuc": amap.get(row["ma_khu_vuc"], (None, 99))[0]}

    def get_table_by_code(self, so_ban: str) -> dict | None:
        res = self._client.table("ban").select("*").ilike("so_ban", so_ban.strip()).limit(1).execute()
        return res.data[0] if res.data else None

    def create_table(self, *, so_ban: str, suc_chua: int, ma_khu_vuc: str, ghi_chu: str | None) -> dict:
        res = (
            self._client.table("ban")
            .insert(
                {
                    "so_ban": so_ban.strip().upper(),
                    "suc_chua": suc_chua,
                    "trang_thai": "TRONG",
                    "ma_khu_vuc": ma_khu_vuc,
                    "ghi_chu": ghi_chu,
                }
            )
            .execute()
        )
        return self.get_table(res.data[0]["ma_ban"])

    def update_table(self, ma_ban: str, fields: dict) -> dict | None:
        if fields:
            clean = {**fields, "updated_at": datetime.now(timezone.utc).isoformat()}
            self._client.table("ban").update(clean).eq("ma_ban", ma_ban).execute()
        return self.get_table(ma_ban)

    def delete_table(self, ma_ban: str) -> None:
        self._client.table("ban").delete().eq("ma_ban", ma_ban).execute()

    def set_tables_status(self, ban_ids: list[str], status: TableStatus) -> list[dict]:
        self._client.rpc(
            "fn_m1_set_table_status",
            {"p_ban_ids": ban_ids, "p_status": status.value},
        ).execute()
        rows = self._client.table("ban").select("*").in_("ma_ban", ban_ids).execute().data or []
        amap = self._area_map()
        return [{**r, "ten_khu_vuc": amap.get(r["ma_khu_vuc"], (None, 99))[0]} for r in rows]

    # --- Customers & Reservations ---
    def upsert_customer(self, ten_kh: str, so_dien_thoai: str) -> dict:
        phone = so_dien_thoai.strip()
        existing = self._client.table("khach_hang").select("*").eq("so_dien_thoai", phone).limit(1).execute()
        if existing.data:
            row = existing.data[0]
            if ten_kh.strip() and ten_kh.strip() != row["ten_kh"]:
                updated = (
                    self._client.table("khach_hang")
                    .update({"ten_kh": ten_kh.strip()})
                    .eq("ma_kh", row["ma_kh"])
                    .execute()
                )
                return updated.data[0]
            return row
        created = (
            self._client.table("khach_hang")
            .insert({"ten_kh": ten_kh.strip(), "so_dien_thoai": phone})
            .execute()
        )
        return created.data[0]

    def _enrich_reservations(self, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        tables = {t["ma_ban"]: t for t in (self._client.table("ban").select("*").execute().data or [])}
        amap = self._area_map()
        custs = {c["ma_kh"]: c for c in (self._client.table("khach_hang").select("*").execute().data or [])}
        result = []
        for r in rows:
            tbl = tables.get(r["ma_ban"], {})
            cust = custs.get(r["ma_kh"], {})
            result.append(
                {
                    **r,
                    "so_ban": tbl.get("so_ban", ""),
                    "ten_khu_vuc": amap.get(tbl.get("ma_khu_vuc", ""), (None, 99))[0],
                    "ten_kh": cust.get("ten_kh", ""),
                    "so_dien_thoai": cust.get("so_dien_thoai", ""),
                }
            )
        return result

    def list_reservations(self, trang_thai: ReservationStatus | None = None) -> list[dict]:
        q = self._client.table("dat_ban").select("*")
        if trang_thai:
            q = q.eq("trang_thai", trang_thai.value)
        rows = q.order("thoi_gian_den").execute().data or []
        return self._enrich_reservations(rows)

    def get_reservation(self, ma_dat_ban: str) -> dict | None:
        res = self._client.table("dat_ban").select("*").eq("ma_dat_ban", ma_dat_ban).limit(1).execute()
        if not res.data:
            return None
        return self._enrich_reservations(res.data)[0]

    def find_active_reservations_for_table(self, ma_ban: str) -> list[dict]:
        res = (
            self._client.table("dat_ban")
            .select("*")
            .eq("ma_ban", ma_ban)
            .eq("trang_thai", "CHO_DEN")
            .execute()
        )
        return res.data or []

    def create_reservation(
        self,
        *,
        ma_ban: str,
        ma_kh: str,
        ma_nv: str | None,
        thoi_gian_den: datetime,
        so_khach: int,
        ghi_chu: str | None,
    ) -> dict:
        payload = {
            "ma_ban": ma_ban,
            "ma_kh": ma_kh,
            "ma_nv": ma_nv,
            "thoi_gian_den": thoi_gian_den.isoformat(),
            "so_khach": so_khach,
            "trang_thai": "CHO_DEN",
            "ghi_chu": ghi_chu,
        }
        res = self._client.table("dat_ban").insert(payload).execute()
        table = self.get_table(ma_ban)
        if table and table["trang_thai"] == "TRONG":
            self.set_tables_status([ma_ban], TableStatus.DA_DAT)
        return self.get_reservation(res.data[0]["ma_dat_ban"])

    def update_reservation_status(self, ma_dat_ban: str, trang_thai: ReservationStatus) -> dict | None:
        self._client.table("dat_ban").update(
            {"trang_thai": trang_thai.value, "updated_at": datetime.now(timezone.utc).isoformat()}
        ).eq("ma_dat_ban", ma_dat_ban).execute()
        return self.get_reservation(ma_dat_ban)

    def expire_overdue_reservations(self, *, hold_minutes: int = 15, now: datetime | None = None) -> int:
        res = self._client.rpc("fn_m1_expire_overdue_reservations", {}).execute()
        return int(res.data or 0)

    # --- Seed dữ liệu mẫu lên Supabase Cloud (idempotent) ---
    def seed_if_empty(self) -> dict[str, int]:
        existing_staff = self._client.table("nhan_vien").select("ma_nv", count="exact").execute()
        if (existing_staff.count or 0) > 0:
            return {"already_seeded": 1}

        now = datetime.now(timezone.utc)
        staff_seed = [
            ("11111111-1111-1111-1111-111111111101", "Nguyễn Đình Huy", "quanly01", "QUAN_LY", "0901000001", True),
            ("11111111-1111-1111-1111-111111111102", "Nguyễn Công Huy", "phucvu01", "PHUC_VU", "0901000002", True),
            ("11111111-1111-1111-1111-111111111103", "Nguyễn Hoàng Long", "bep01", "BEP_QUAY_BIA", "0901000003", True),
            ("11111111-1111-1111-1111-111111111104", "Hoàng Quốc Việt", "thungan01", "THU_NGAN", "0901000004", True),
            ("11111111-1111-1111-1111-111111111105", "Trần Văn Khóa", "nghiviec01", "PHUC_VU", "0901000005", False),
        ]

        # Tìm danh sách auth users hiện có để tránh lỗi trùng email nếu chạy lại
        auth_by_email: dict[str, str] = {}
        try:
            users = self._client.auth.admin.list_users()
            for u in users:
                if getattr(u, "email", None):
                    auth_by_email[u.email] = str(u.id)
        except Exception:
            pass

        for ma_nv, ho_ten, username, role, phone, active in staff_seed:
            email = f"{username}@biahoi.local"
            auth_id = auth_by_email.get(email)
            if not auth_id:
                created_auth = self._client.auth.admin.create_user(
                    {
                        "email": email,
                        "password": "123456",
                        "email_confirm": True,
                        "app_metadata": {
                            "vai_tro": role,
                            "ma_nv": ma_nv,
                            "ten_dang_nhap": username,
                            "ho_ten": ho_ten,
                        },
                    }
                )
                auth_id = str(created_auth.user.id)
            else:
                self._client.auth.admin.update_user_by_id(
                    auth_id,
                    {
                        "app_metadata": {
                            "vai_tro": role,
                            "ma_nv": ma_nv,
                            "ten_dang_nhap": username,
                            "ho_ten": ho_ten,
                        }
                    },
                )
            self._client.table("nhan_vien").insert(
                {
                    "ma_nv": ma_nv,
                    "auth_user_id": auth_id,
                    "ho_ten": ho_ten,
                    "ten_dang_nhap": username,
                    "vai_tro": role,
                    "so_dien_thoai": phone,
                    "trang_thai": active,
                }
            ).execute()

        areas = [
            ("22222222-2222-2222-2222-222222222201", "Sân vườn", "Khu vực thoáng mát ngoài trời, gần quầy rót bia hơi", 1),
            ("22222222-2222-2222-2222-222222222202", "Trong nhà", "Phòng điều hòa tầng 1, thuận tiện tránh mưa gió", 2),
            ("22222222-2222-2222-2222-222222222203", "Phòng VIP", "Phòng riêng yên tĩnh cho nhóm khách đặt tiệc, tiếp khách", 3),
        ]
        self._client.table("khu_vuc").insert(
            [{"ma_khu_vuc": a[0], "ten_khu_vuc": a[1], "mo_ta": a[2], "thu_tu": a[3]} for a in areas]
        ).execute()

        sv, tn, vip = areas[0][0], areas[1][0], areas[2][0]
        tables = [
            ("33333333-3333-3333-3333-333333333301", "SV01", 4, "DANG_PHUC_VU", sv, "Gần quầy bia"),
            ("33333333-3333-3333-3333-333333333302", "SV02", 4, "TRONG", sv, None),
            ("33333333-3333-3333-3333-333333333303", "SV03", 6, "DA_DAT", sv, "Khách quen anh Minh"),
            ("33333333-3333-3333-3333-333333333304", "SV04", 6, "CHO_THANH_TOAN", sv, None),
            ("33333333-3333-3333-3333-333333333305", "SV05", 6, "TRONG", sv, None),
            ("33333333-3333-3333-3333-333333333306", "TN01", 4, "TRONG", tn, "Gần cửa sổ"),
            ("33333333-3333-3333-3333-333333333307", "TN02", 4, "DANG_PHUC_VU", tn, None),
            ("33333333-3333-3333-3333-333333333308", "TN03", 6, "TRONG", tn, None),
            ("33333333-3333-3333-3333-333333333309", "TN04", 8, "TRONG", tn, "Ghép đôi được"),
            ("33333333-3333-3333-3333-333333333310", "TN05", 8, "DA_DAT", tn, "Đoàn công ty đặt"),
            ("33333333-3333-3333-3333-333333333311", "VIP01", 10, "TRONG", vip, "Có TV"),
            ("33333333-3333-3333-3333-333333333312", "VIP02", 12, "TRONG", vip, "Phòng lớn"),
        ]
        self._client.table("ban").insert(
            [
                {
                    "ma_ban": t[0],
                    "so_ban": t[1],
                    "suc_chua": t[2],
                    "trang_thai": t[3],
                    "ma_khu_vuc": t[4],
                    "ghi_chu": t[5],
                }
                for t in tables
            ]
        ).execute()

        customers = [
            ("44444444-4444-4444-4444-444444444401", "Anh Minh (Công ty Xây dựng)", "0912345678", "Hay ngồi sân vườn"),
            ("44444444-4444-4444-4444-444444444402", "Chị Lan (Đặt bàn trưa/tối)", "0987654321", "Ưu tiên trong nhà"),
        ]
        self._client.table("khach_hang").insert(
            [
                {"ma_kh": c[0], "ten_kh": c[1], "so_dien_thoai": c[2], "ghi_chu": c[3]}
                for c in customers
            ]
        ).execute()

        reservations = [
            {
                "ma_dat_ban": "55555555-5555-5555-5555-555555555501",
                "ma_ban": "33333333-3333-3333-3333-333333333310",
                "ma_kh": customers[1][0],
                "ma_nv": staff_seed[1][0],
                "thoi_gian_den": (now + timedelta(minutes=45)).isoformat(),
                "so_khach": 6,
                "trang_thai": "CHO_DEN",
                "ghi_chu": "Chuẩn bị trước 1 bình bia 3L",
            },
            {
                "ma_dat_ban": "55555555-5555-5555-5555-555555555502",
                "ma_ban": "33333333-3333-3333-3333-333333333303",
                "ma_kh": customers[0][0],
                "ma_nv": staff_seed[1][0],
                "thoi_gian_den": (now - timedelta(minutes=20)).isoformat(),
                "so_khach": 5,
                "trang_thai": "CHO_DEN",
                "ghi_chu": "Khách hẹn 20 phút trước chưa tới",
            },
        ]
        self._client.table("dat_ban").insert(reservations).execute()
        return {"nhan_vien": 5, "khu_vuc": 3, "ban": 12, "khach_hang": 2, "dat_ban": 2}
