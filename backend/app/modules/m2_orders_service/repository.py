"""
Tầng Repository (Persistency Mechanism) cho 4 bảng Single-Writer Module 2:
don_phuc_vu, don_phuc_vu_ban, chi_tiet_order, lich_su_ban.
Hỗ trợ 2 chế độ giống Module 1:
  - LocalSQLiteM2Repository: dùng chung file SQLite với M1 cho demo local & pytest độc lập.
  - SupabaseM2Repository: kết nối trực tiếp Supabase Cloud PostgreSQL khi cấu hình đủ .env.
"""

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from app.modules.m2_orders_service.schemas import KdsStatus, OrderStatus, StationType, TableEventType


class LocalSQLiteM2Repository:
    """Repository SQLite cho Module 2 (đồng bộ cấu trúc 002_m2_orders_service.sql)."""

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
                CREATE TABLE IF NOT EXISTS don_phuc_vu (
                    ma_don          TEXT PRIMARY KEY,
                    ma_don_code     TEXT NOT NULL UNIQUE,
                    ma_nv           TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    ma_dat_ban      TEXT REFERENCES dat_ban(ma_dat_ban) ON DELETE SET NULL,
                    so_khach        INTEGER NOT NULL DEFAULT 1 CHECK (so_khach > 0),
                    dot_hien_tai    INTEGER NOT NULL DEFAULT 0 CHECK (dot_hien_tai >= 0),
                    trang_thai      TEXT NOT NULL DEFAULT 'DANG_MO' CHECK (
                        trang_thai IN ('DANG_MO', 'CHO_THANH_TOAN', 'DA_THANH_TOAN', 'DA_HUY')
                    ),
                    don_goc_id      TEXT REFERENCES don_phuc_vu(ma_don) ON DELETE SET NULL,
                    don_gop_vao_id  TEXT REFERENCES don_phuc_vu(ma_don) ON DELETE SET NULL,
                    ghi_chu         TEXT,
                    thoi_gian_mo    TEXT NOT NULL,
                    thoi_gian_dong  TEXT NULL,
                    updated_at      TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS don_phuc_vu_ban (
                    ma_don_ban      TEXT PRIMARY KEY,
                    ma_don          TEXT NOT NULL REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE,
                    ma_ban          TEXT NOT NULL REFERENCES ban(ma_ban) ON DELETE RESTRICT,
                    la_ban_chinh    INTEGER NOT NULL DEFAULT 0,
                    dang_phuc_vu    INTEGER NOT NULL DEFAULT 1,
                    thoi_gian_gan   TEXT NOT NULL,
                    thoi_gian_roi   TEXT NULL
                );

                CREATE UNIQUE INDEX IF NOT EXISTS uq_m2_qt1_ban_dang_mo
                    ON don_phuc_vu_ban (ma_ban)
                    WHERE dang_phuc_vu = 1;

                CREATE TABLE IF NOT EXISTS chi_tiet_order (
                    ma_chi_tiet                 TEXT PRIMARY KEY,
                    ma_don                      TEXT NOT NULL REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE,
                    ma_mon                      TEXT NOT NULL,
                    ten_mon_snapshot            TEXT NOT NULL,
                    don_vi_tinh_snapshot        TEXT NOT NULL DEFAULT 'Phần',
                    tram_che_bien               TEXT NOT NULL CHECK (tram_che_bien IN ('QUAY_BIA', 'BEP_NONG')),
                    dot_goi                     INTEGER NOT NULL DEFAULT 1 CHECK (dot_goi >= 1),
                    so_luong                    INTEGER NOT NULL CHECK (so_luong > 0),
                    don_gia_tai_thoi_diem_goi   INTEGER NOT NULL CHECK (don_gia_tai_thoi_diem_goi > 0),
                    ghi_chu                     TEXT,
                    trang_thai                  TEXT NOT NULL DEFAULT 'CHO_CHE_BIEN' CHECK (
                        trang_thai IN ('CHO_CHE_BIEN', 'DANG_LAM', 'DA_RA_MON', 'DA_HUY', 'HET_MON')
                    ),
                    nguoi_goi                   TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    nguoi_duyet_huy             TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    ly_do_huy                   TEXT NULL,
                    thoi_gian_goi               TEXT NOT NULL,
                    thoi_gian_huy               TEXT NULL,
                    updated_at                  TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS lich_su_ban (
                    ma_lich_su      TEXT PRIMARY KEY,
                    loai_bien_dong  TEXT NOT NULL CHECK (
                        loai_bien_dong IN (
                            'MO_BAN', 'CHUYEN_BAN', 'GOP_BAN', 'TACH_BAN',
                            'TACH_DON', 'YEU_CAU_THANH_TOAN', 'DONG_DON'
                        )
                    ),
                    ma_don_nguon    TEXT NOT NULL REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE,
                    ma_don_dich     TEXT REFERENCES don_phuc_vu(ma_don) ON DELETE SET NULL,
                    ma_ban_nguon    TEXT REFERENCES ban(ma_ban) ON DELETE SET NULL,
                    ma_ban_dich     TEXT REFERENCES ban(ma_ban) ON DELETE SET NULL,
                    nguoi_thuc_hien TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    chi_tiet        TEXT,
                    thoi_gian       TEXT NOT NULL
                );

                -- Bảng M3 dự phòng ở chế độ local SQLite (khớp 003_m3_menu_kds.sql & 005_seed.sql)
                CREATE TABLE IF NOT EXISTS danh_muc_mon (
                    ma_danh_muc     TEXT PRIMARY KEY,
                    ten_danh_muc    TEXT NOT NULL UNIQUE,
                    tram_che_bien   TEXT NOT NULL CHECK (tram_che_bien IN ('QUAY_BIA', 'BEP_NONG')),
                    thu_tu          INTEGER NOT NULL DEFAULT 1,
                    trang_thai      INTEGER NOT NULL DEFAULT 1,
                    created_at      TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS mon_an (
                    ma_mon              TEXT PRIMARY KEY,
                    ma_mon_code         TEXT NOT NULL UNIQUE,
                    ten_mon             TEXT NOT NULL,
                    ma_danh_muc         TEXT NOT NULL REFERENCES danh_muc_mon(ma_danh_muc) ON DELETE RESTRICT,
                    don_vi_tinh         TEXT NOT NULL,
                    don_gia             INTEGER NOT NULL CHECK (don_gia > 0),
                    con_mon             INTEGER NOT NULL DEFAULT 1,
                    so_luong_con_lai    INTEGER NULL CHECK (so_luong_con_lai IS NULL OR so_luong_con_lai >= 0),
                    mo_ta               TEXT,
                    created_at          TEXT NOT NULL,
                    updated_at          TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS phieu_che_bien (
                    ma_phieu            TEXT PRIMARY KEY,
                    ma_don              TEXT NOT NULL REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE,
                    ma_chi_tiet         TEXT NOT NULL UNIQUE REFERENCES chi_tiet_order(ma_chi_tiet) ON DELETE CASCADE,
                    ma_mon              TEXT NOT NULL REFERENCES mon_an(ma_mon) ON DELETE RESTRICT,
                    so_ban              TEXT NOT NULL,
                    dot_goi             INTEGER NOT NULL DEFAULT 1,
                    so_luong            INTEGER NOT NULL CHECK (so_luong > 0),
                    ghi_chu             TEXT,
                    tram_che_bien       TEXT NOT NULL CHECK (tram_che_bien IN ('QUAY_BIA', 'BEP_NONG')),
                    trang_thai          TEXT NOT NULL DEFAULT 'CHO_CHE_BIEN',
                    nguoi_xu_ly         TEXT REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL,
                    thoi_gian_tao       TEXT NOT NULL,
                    thoi_gian_cap_nhat  TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_don_phuc_vu_trang_thai ON don_phuc_vu(trang_thai, thoi_gian_mo);
                CREATE INDEX IF NOT EXISTS idx_don_phuc_vu_ban_ma_don ON don_phuc_vu_ban(ma_don, dang_phuc_vu);
                CREATE INDEX IF NOT EXISTS idx_chi_tiet_order_don_dot ON chi_tiet_order(ma_don, dot_goi, trang_thai);
                CREATE INDEX IF NOT EXISTS idx_lich_su_ban_don ON lich_su_ban(ma_don_nguon, thoi_gian);
                """
            )
            self._seed_menu_if_empty(conn)
            self._seed_demo_orders_if_empty(conn)

    def _seed_menu_if_empty(self, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT COUNT(*) FROM danh_muc_mon").fetchone()[0] > 0:
            return
        now_iso = datetime.now(timezone.utc).isoformat()
        categories = [
            ("66666666-6666-6666-6666-666666666601", "Bia hơi & Bia chai", "QUAY_BIA", 1),
            ("66666666-6666-6666-6666-666666666602", "Đồ uống khác", "QUAY_BIA", 2),
            ("66666666-6666-6666-6666-666666666603", "Đồ nhắm nhanh", "BEP_NONG", 3),
            ("66666666-6666-6666-6666-666666666604", "Món nướng / Xào / Lẩu", "BEP_NONG", 4),
        ]
        for cat_id, name, station, order_no in categories:
            conn.execute(
                """
                INSERT INTO danh_muc_mon (ma_danh_muc, ten_danh_muc, tram_che_bien, thu_tu, trang_thai, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (cat_id, name, station, order_no, now_iso),
            )

        c_bia, c_du, c_nn, c_bc = [c[0] for c in categories]
        menu_items = [
            ("77777777-7777-7777-7777-777777777701", "M-BIA01", "Bia hơi Hà Nội (cốc 330ml)", c_bia, "Cốc", 12000, 1, None, "Bia tươi rót lạnh tại quầy"),
            ("77777777-7777-7777-7777-777777777702", "M-BIA02", "Bia hơi Hà Nội (bình 1 lít)", c_bia, "Bình", 35000, 1, None, "Bình giữ lạnh cho bàn nhóm"),
            ("77777777-7777-7777-7777-777777777703", "M-BIA03", "Tháp bia tươi 3 lít", c_bia, "Tháp", 105000, 1, None, "Tháp bia kèm lõi đá trung tâm"),
            ("77777777-7777-7777-7777-777777777704", "M-BIA04", "Bia Trúc Bạch chai", c_bia, "Chai", 28000, 1, None, "Ướp lạnh sẵn tại quầy bar"),
            ("77777777-7777-7777-7777-777777777705", "M-DU01", "Nước ngọt Coca-Cola / Pepsi", c_du, "Lon", 15000, 1, None, "Phục vụ kèm cốc đá"),
            ("77777777-7777-7777-7777-777777777706", "M-DU02", "Nước suối đóng chai 500ml", c_du, "Chai", 10000, 1, None, "Nước tinh khiết ướp mát"),
            ("77777777-7777-7777-7777-777777777707", "M-DU03", "Trà đá bình", c_du, "Bình", 10000, 1, None, "Bình trà đá phục vụ tại bàn"),
            ("77777777-7777-7777-7777-777777777708", "M-NN01", "Lạc luộc muối vừng", c_nn, "Đĩa", 25000, 1, None, "Món nhắm khai vị ra nhanh"),
            ("77777777-7777-7777-7777-777777777709", "M-NN02", "Nem chua rán giòn", c_nn, "Đĩa", 55000, 1, None, "10 chiếc kèm tương ớt"),
            ("77777777-7777-7777-7777-777777777710", "M-NN03", "Đậu phụ rán tẩm hành", c_nn, "Đĩa", 45000, 1, None, "Đậu Mơ rán giòn tẩm nước mắm hành"),
            ("77777777-7777-7777-7777-777777777711", "M-NN04", "Dưa chuột chẻ / Rau củ chấm muối vừng", c_nn, "Đĩa", 30000, 1, None, "Đồ nguội giải ngấy"),
            ("77777777-7777-7777-7777-777777777712", "M-BC01", "Bò xào cần tỏi", c_bc, "Đĩa", 145000, 1, None, "Thịt bò xào lửa lớn"),
            ("77777777-7777-7777-7777-777777777713", "M-BC02", "Vịt nướng than hoa nguyên con", c_bc, "Con", 240000, 1, 8, "Giới hạn số lượng theo mẻ nướng trong ca"),
            ("77777777-7777-7777-7777-777777777714", "M-BC03", "Mực khô nướng loại 1", c_bc, "Con", 190000, 1, 10, "Mực câu Cửa Lò nướng cồn"),
            ("77777777-7777-7777-7777-777777777715", "M-BC04", "Cá chép om dưa (nồi lẩu)", c_bc, "Nồi", 280000, 1, 6, "Giới hạn theo cá tươi nhập trong ngày"),
        ]
        for row in menu_items:
            conn.execute(
                """
                INSERT INTO mon_an (
                    ma_mon, ma_mon_code, ten_mon, ma_danh_muc, don_vi_tinh,
                    don_gia, con_mon, so_luong_con_lai, mo_ta, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*row, now_iso, now_iso),
            )

    def _seed_demo_orders_if_empty(self, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT COUNT(*) FROM don_phuc_vu").fetchone()[0] > 0:
            return
        # Chỉ seed đơn mẫu nếu M1 đã seed sẵn bàn SV01 và TN02
        sv01 = conn.execute("SELECT ma_ban, so_ban FROM ban WHERE ma_ban = '33333333-3333-3333-3333-333333333301'").fetchone()
        tn02 = conn.execute("SELECT ma_ban, so_ban FROM ban WHERE ma_ban = '33333333-3333-3333-3333-333333333307'").fetchone()
        waiter = conn.execute("SELECT ma_nv FROM nhan_vien WHERE ten_dang_nhap = 'phucvu01'").fetchone()
        if not sv01 or not waiter:
            return

        now_iso = datetime.now(timezone.utc).isoformat()
        ma_nv = waiter["ma_nv"]

        # Đơn mẫu 1: Bàn SV01 đang phục vụ 2 đợt (đủ trạng thái CHO_CHE_BIEN, DANG_LAM, DA_RA_MON để demo hủy món)
        don1 = "88888888-8888-8888-8888-888888888801"
        conn.execute(
            """
            INSERT INTO don_phuc_vu (
                ma_don, ma_don_code, ma_nv, so_khach, dot_hien_tai, trang_thai,
                ghi_chu, thoi_gian_mo, updated_at
            )
            VALUES (?, 'DPV-DEMO-001', ?, 4, 2, 'DANG_MO', 'Khách ngồi sân vườn, gọi bia lạnh', ?, ?)
            """,
            (don1, ma_nv, now_iso, now_iso),
        )
        conn.execute(
            """
            INSERT INTO don_phuc_vu_ban (ma_don_ban, ma_don, ma_ban, la_ban_chinh, dang_phuc_vu, thoi_gian_gan)
            VALUES ('88888888-8888-8888-8888-888888888811', ?, ?, 1, 1, ?)
            """,
            (don1, sv01["ma_ban"], now_iso),
        )
        items_don1 = [
            ("99999999-9999-9999-9999-999999999901", "77777777-7777-7777-7777-777777777701", "Bia hơi Hà Nội (cốc 330ml)", "Cốc", "QUAY_BIA", 1, 4, 12000, "Rót ít bọt", "DA_RA_MON"),
            ("99999999-9999-9999-9999-999999999902", "77777777-7777-7777-7777-777777777708", "Lạc luộc muối vừng", "Đĩa", "BEP_NONG", 1, 1, 25000, None, "DA_RA_MON"),
            ("99999999-9999-9999-9999-999999999903", "77777777-7777-7777-7777-777777777712", "Bò xào cần tỏi", "Đĩa", "BEP_NONG", 1, 1, 145000, "Ít cay, không hành tây", "DANG_LAM"),
            ("99999999-9999-9999-9999-999999999904", "77777777-7777-7777-7777-777777777702", "Bia hơi Hà Nội (bình 1 lít)", "Bình", "QUAY_BIA", 2, 2, 35000, "Đợt 2 gọi thêm", "CHO_CHE_BIEN"),
            ("99999999-9999-9999-9999-999999999905", "77777777-7777-7777-7777-777777777709", "Nem chua rán giòn", "Đĩa", "BEP_NONG", 2, 1, 55000, "Rán kỹ", "CHO_CHE_BIEN"),
        ]
        for ct_id, mon_id, ten, dvt, tram, dot, sl, gia, gc, tt in items_don1:
            conn.execute(
                """
                INSERT INTO chi_tiet_order (
                    ma_chi_tiet, ma_don, ma_mon, ten_mon_snapshot, don_vi_tinh_snapshot,
                    tram_che_bien, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, ghi_chu,
                    trang_thai, nguoi_goi, thoi_gian_goi, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ct_id, don1, mon_id, ten, dvt, tram, dot, sl, gia, gc, tt, ma_nv, now_iso, now_iso),
            )
            conn.execute(
                """
                INSERT INTO phieu_che_bien (
                    ma_phieu, ma_don, ma_chi_tiet, ma_mon, so_ban, dot_goi, so_luong,
                    ghi_chu, tram_che_bien, trang_thai, thoi_gian_tao, thoi_gian_cap_nhat
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), don1, ct_id, mon_id, sv01["so_ban"], dot, sl, gc, tram, tt, now_iso, now_iso),
            )
        conn.execute(
            """
            INSERT INTO lich_su_ban (ma_lich_su, loai_bien_dong, ma_don_nguon, ma_ban_nguon, nguoi_thuc_hien, chi_tiet, thoi_gian)
            VALUES (?, 'MO_BAN', ?, ?, ?, 'Mở bàn SV01 (4 khách)', ?)
            """,
            (str(uuid.uuid4()), don1, sv01["ma_ban"], ma_nv, now_iso),
        )

        # Đơn mẫu 2: Bàn TN02 đang phục vụ 1 đợt (thuận tiện demo Gộp 2 đơn mở)
        if tn02:
            don2 = "88888888-8888-8888-8888-888888888802"
            conn.execute(
                """
                INSERT INTO don_phuc_vu (
                    ma_don, ma_don_code, ma_nv, so_khach, dot_hien_tai, trang_thai,
                    ghi_chu, thoi_gian_mo, updated_at
                )
                VALUES (?, 'DPV-DEMO-002', ?, 3, 1, 'DANG_MO', 'Khách trong nhà', ?, ?)
                """,
                (don2, ma_nv, now_iso, now_iso),
            )
            conn.execute(
                """
                INSERT INTO don_phuc_vu_ban (ma_don_ban, ma_don, ma_ban, la_ban_chinh, dang_phuc_vu, thoi_gian_gan)
                VALUES ('88888888-8888-8888-8888-888888888812', ?, ?, 1, 1, ?)
                """,
                (don2, tn02["ma_ban"], now_iso),
            )
            items_don2 = [
                ("99999999-9999-9999-9999-999999999906", "77777777-7777-7777-7777-777777777703", "Tháp bia tươi 3 lít", "Tháp", "QUAY_BIA", 1, 1, 105000, None, "DA_RA_MON"),
                ("99999999-9999-9999-9999-999999999907", "77777777-7777-7777-7777-777777777710", "Đậu phụ rán tẩm hành", "Đĩa", "BEP_NONG", 1, 1, 45000, "Rán vàng đều", "CHO_CHE_BIEN"),
            ]
            for ct_id, mon_id, ten, dvt, tram, dot, sl, gia, gc, tt in items_don2:
                conn.execute(
                    """
                    INSERT INTO chi_tiet_order (
                        ma_chi_tiet, ma_don, ma_mon, ten_mon_snapshot, don_vi_tinh_snapshot,
                        tram_che_bien, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, ghi_chu,
                        trang_thai, nguoi_goi, thoi_gian_goi, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ct_id, don2, mon_id, ten, dvt, tram, dot, sl, gia, gc, tt, ma_nv, now_iso, now_iso),
                )
                conn.execute(
                    """
                    INSERT INTO phieu_che_bien (
                        ma_phieu, ma_don, ma_chi_tiet, ma_mon, so_ban, dot_goi, so_luong,
                        ghi_chu, tram_che_bien, trang_thai, thoi_gian_tao, thoi_gian_cap_nhat
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (str(uuid.uuid4()), don2, ct_id, mon_id, tn02["so_ban"], dot, sl, gc, tram, tt, now_iso, now_iso),
                )
            conn.execute(
                """
                INSERT INTO lich_su_ban (ma_lich_su, loai_bien_dong, ma_don_nguon, ma_ban_nguon, nguoi_thuc_hien, chi_tiet, thoi_gian)
                VALUES (?, 'MO_BAN', ?, ?, ?, 'Mở bàn TN02 (3 khách)', ?)
                """,
                (str(uuid.uuid4()), don2, tn02["ma_ban"], ma_nv, now_iso),
            )

    # =========================================================================
    # Menu & KDS Helpers (phục vụ IMenuKdsService adapter khi chạy local/test)
    # =========================================================================
    def list_menu_catalog(self, include_unavailable: bool = True) -> list[dict]:
        query = """
            SELECT
                m.ma_mon, m.ma_mon_code, m.ten_mon, m.ma_danh_muc,
                dm.ten_danh_muc, dm.tram_che_bien, m.don_vi_tinh,
                m.don_gia, m.con_mon, m.so_luong_con_lai, m.mo_ta
            FROM mon_an m
            JOIN danh_muc_mon dm ON dm.ma_danh_muc = m.ma_danh_muc
            WHERE dm.trang_thai = 1
        """
        if not include_unavailable:
            query += " AND m.con_mon = 1"
        query += " ORDER BY dm.thu_tu ASC, m.ma_mon_code ASC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query).fetchall()]

    def get_menu_item_snapshot(self, ma_mon: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    m.ma_mon, m.ma_mon_code, m.ten_mon, m.ma_danh_muc,
                    dm.ten_danh_muc, dm.tram_che_bien, m.don_vi_tinh,
                    m.don_gia, m.con_mon, m.so_luong_con_lai, m.mo_ta
                FROM mon_an m
                JOIN danh_muc_mon dm ON dm.ma_danh_muc = m.ma_danh_muc
                WHERE m.ma_mon = ?
                """,
                (ma_mon,),
            ).fetchone()
            return dict(row) if row else None

    def set_menu_item_price_or_availability(
        self,
        ma_mon: str,
        *,
        don_gia: int | None = None,
        con_mon: bool | None = None,
        so_luong_con_lai: int | None = None,
        update_stock: bool = False,
    ) -> None:
        """Helper nội bộ cho test QT2/QT3 (không phải API M3)."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            if don_gia is not None:
                conn.execute("UPDATE mon_an SET don_gia = ?, updated_at = ? WHERE ma_mon = ?", (don_gia, now_iso, ma_mon))
            if con_mon is not None:
                conn.execute("UPDATE mon_an SET con_mon = ?, updated_at = ? WHERE ma_mon = ?", (1 if con_mon else 0, now_iso, ma_mon))
            if update_stock:
                conn.execute(
                    "UPDATE mon_an SET so_luong_con_lai = ?, con_mon = CASE WHEN ? = 0 THEN 0 ELSE con_mon END, updated_at = ? WHERE ma_mon = ?",
                    (so_luong_con_lai, so_luong_con_lai, now_iso, ma_mon),
                )

    def dispatch_kds_tickets(self, ma_don: str, items: list[dict]) -> list[dict]:
        """Tạo phiếu KDS idempotent theo ma_chi_tiet (khớp hợp đồng M2->M3 trong Rubric_Mapping.md)."""
        now_iso = datetime.now(timezone.utc).isoformat()
        created: list[dict] = []
        with self._connect() as conn:
            for it in items:
                existing = conn.execute(
                    "SELECT * FROM phieu_che_bien WHERE ma_chi_tiet = ?",
                    (str(it["ma_chi_tiet"]),),
                ).fetchone()
                if existing:
                    created.append(dict(existing))
                    continue

                mon = conn.execute(
                    """
                    SELECT m.ma_mon, m.con_mon, m.so_luong_con_lai, dm.tram_che_bien
                    FROM mon_an m
                    JOIN danh_muc_mon dm ON dm.ma_danh_muc = m.ma_danh_muc
                    WHERE m.ma_mon = ?
                    """,
                    (str(it["ma_mon"]),),
                ).fetchone()
                if not mon:
                    continue

                # Trừ tồn nếu món có theo dõi so_luong_con_lai
                if mon["so_luong_con_lai"] is not None:
                    new_stock = max(0, int(mon["so_luong_con_lai"]) - int(it["so_luong"]))
                    conn.execute(
                        "UPDATE mon_an SET so_luong_con_lai = ?, con_mon = CASE WHEN ? = 0 THEN 0 ELSE con_mon END, updated_at = ? WHERE ma_mon = ?",
                        (new_stock, new_stock, now_iso, str(it["ma_mon"])),
                    )

                ma_phieu = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO phieu_che_bien (
                        ma_phieu, ma_don, ma_chi_tiet, ma_mon, so_ban, dot_goi, so_luong,
                        ghi_chu, tram_che_bien, trang_thai, thoi_gian_tao, thoi_gian_cap_nhat
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'CHO_CHE_BIEN', ?, ?)
                    """,
                    (
                        ma_phieu,
                        ma_don,
                        str(it["ma_chi_tiet"]),
                        str(it["ma_mon"]),
                        str(it["so_ban"]),
                        int(it["dot_goi"]),
                        int(it["so_luong"]),
                        it.get("ghi_chu"),
                        mon["tram_che_bien"],
                        now_iso,
                        now_iso,
                    ),
                )
                row = conn.execute("SELECT * FROM phieu_che_bien WHERE ma_phieu = ?", (ma_phieu,)).fetchone()
                if row:
                    created.append(dict(row))
        return created

    def list_kds_tickets_for_order(self, ma_don: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM phieu_che_bien WHERE ma_don = ? ORDER BY dot_goi ASC, thoi_gian_tao ASC",
                (ma_don,),
            ).fetchall()
            return [dict(r) for r in rows]

    def sync_kds_ticket_for_item(
        self,
        ma_chi_tiet: str,
        *,
        so_luong: int | None = None,
        ghi_chu: str | None = None,
        trang_thai: str | None = None,
        so_ban: str | None = None,
        ma_don: str | None = None,
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        fields: list[str] = ["thoi_gian_cap_nhat = ?"]
        vals: list = [now_iso]
        if so_luong is not None:
            fields.append("so_luong = ?")
            vals.append(so_luong)
        if ghi_chu is not None:
            fields.append("ghi_chu = ?")
            vals.append(ghi_chu)
        if trang_thai is not None:
            fields.append("trang_thai = ?")
            vals.append(trang_thai)
        if so_ban is not None:
            fields.append("so_ban = ?")
            vals.append(so_ban)
        if ma_don is not None:
            fields.append("ma_don = ?")
            vals.append(ma_don)
        vals.append(ma_chi_tiet)
        with self._connect() as conn:
            conn.execute(f"UPDATE phieu_che_bien SET {', '.join(fields)} WHERE ma_chi_tiet = ?", vals)
            if trang_thai == KdsStatus.HET_MON.value:
                # Đồng bộ QT2: phiếu sang HET_MON -> khóa mon_an.con_mon = 0
                t = conn.execute("SELECT ma_mon FROM phieu_che_bien WHERE ma_chi_tiet = ?", (ma_chi_tiet,)).fetchone()
                if t:
                    conn.execute("UPDATE mon_an SET con_mon = 0, updated_at = ? WHERE ma_mon = ?", (now_iso, t["ma_mon"]))

    # =========================================================================
    # CRUD Đơn phục vụ & Liên kết bàn
    # =========================================================================
    def get_table_info(self, ma_ban: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT b.*, kv.ten_khu_vuc
                FROM ban b
                LEFT JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
                WHERE b.ma_ban = ?
                """,
                (ma_ban,),
            ).fetchone()
            return dict(row) if row else None

    def get_active_order_for_table(self, ma_ban: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT d.*
                FROM don_phuc_vu_ban db
                JOIN don_phuc_vu d ON d.ma_don = db.ma_don
                WHERE db.ma_ban = ? AND db.dang_phuc_vu = 1
                LIMIT 1
                """,
                (ma_ban,),
            ).fetchone()
            return dict(row) if row else None

    def next_order_code(self) -> str:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        prefix = f"DPV-{today}-"
        with self._connect() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM don_phuc_vu WHERE ma_don_code LIKE ?",
                (f"{prefix}%",),
            ).fetchone()[0]
        return f"{prefix}{count + 1:03d}"

    def create_order(
        self,
        *,
        ma_nv: str | None,
        ma_ban_ids: list[str],
        so_khach: int,
        ma_dat_ban: str | None = None,
        ghi_chu: str | None = None,
        trang_thai: OrderStatus = OrderStatus.DANG_MO,
        don_goc_id: str | None = None,
        dot_hien_tai: int = 0,
    ) -> dict:
        ma_don = str(uuid.uuid4())
        code = self.next_order_code()
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO don_phuc_vu (
                    ma_don, ma_don_code, ma_nv, ma_dat_ban, so_khach, dot_hien_tai,
                    trang_thai, don_goc_id, ghi_chu, thoi_gian_mo, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ma_don, code, ma_nv, ma_dat_ban, so_khach, dot_hien_tai, trang_thai.value, don_goc_id, ghi_chu, now_iso, now_iso),
            )
            for idx, ban_id in enumerate(ma_ban_ids):
                conn.execute(
                    """
                    INSERT INTO don_phuc_vu_ban (
                        ma_don_ban, ma_don, ma_ban, la_ban_chinh, dang_phuc_vu, thoi_gian_gan
                    )
                    VALUES (?, ?, ?, ?, 1, ?)
                    """,
                    (str(uuid.uuid4()), ma_don, ban_id, 1 if idx == 0 else 0, now_iso),
                )
        return self.get_order(ma_don)

    def get_order(self, ma_don: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT d.*, nv.ho_ten AS ten_nhan_vien
                FROM don_phuc_vu d
                LEFT JOIN nhan_vien nv ON nv.ma_nv = d.ma_nv
                WHERE d.ma_don = ?
                """,
                (ma_don,),
            ).fetchone()
            return dict(row) if row else None

    def list_orders(self, trang_thai: OrderStatus | None = None, include_closed: bool = False) -> list[dict]:
        query = """
            SELECT d.*, nv.ho_ten AS ten_nhan_vien
            FROM don_phuc_vu d
            LEFT JOIN nhan_vien nv ON nv.ma_nv = d.ma_nv
        """
        params: list = []
        if trang_thai is not None:
            query += " WHERE d.trang_thai = ?"
            params.append(trang_thai.value)
        elif not include_closed:
            query += " WHERE d.trang_thai IN ('DANG_MO', 'CHO_THANH_TOAN')"
        query += " ORDER BY d.thoi_gian_mo DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def list_order_tables(self, ma_don: str, only_active: bool = True) -> list[dict]:
        query = """
            SELECT
                db.ma_don_ban, db.ma_don, db.ma_ban, db.la_ban_chinh,
                db.dang_phuc_vu, db.thoi_gian_gan, db.thoi_gian_roi,
                b.so_ban, b.suc_chua, b.trang_thai AS trang_thai_ban,
                kv.ten_khu_vuc
            FROM don_phuc_vu_ban db
            JOIN ban b ON b.ma_ban = db.ma_ban
            LEFT JOIN khu_vuc kv ON kv.ma_khu_vuc = b.ma_khu_vuc
            WHERE db.ma_don = ?
        """
        if only_active:
            query += " AND db.dang_phuc_vu = 1"
        query += " ORDER BY db.la_ban_chinh DESC, b.so_ban ASC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, (ma_don,)).fetchall()]

    def attach_table_to_order(self, ma_don: str, ma_ban: str, *, la_ban_chinh: bool = False) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO don_phuc_vu_ban (ma_don_ban, ma_don, ma_ban, la_ban_chinh, dang_phuc_vu, thoi_gian_gan)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (str(uuid.uuid4()), ma_don, ma_ban, 1 if la_ban_chinh else 0, now_iso),
            )

    def detach_table_from_order(self, ma_don: str, ma_ban: str) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE don_phuc_vu_ban
                SET dang_phuc_vu = 0, thoi_gian_roi = ?
                WHERE ma_don = ? AND ma_ban = ? AND dang_phuc_vu = 1
                """,
                (now_iso, ma_don, ma_ban),
            )

    def ensure_primary_table(self, ma_don: str) -> None:
        with self._connect() as conn:
            has_primary = conn.execute(
                "SELECT 1 FROM don_phuc_vu_ban WHERE ma_don = ? AND dang_phuc_vu = 1 AND la_ban_chinh = 1",
                (ma_don,),
            ).fetchone()
            if not has_primary:
                first_row = conn.execute(
                    "SELECT ma_don_ban FROM don_phuc_vu_ban WHERE ma_don = ? AND dang_phuc_vu = 1 ORDER BY thoi_gian_gan ASC LIMIT 1",
                    (ma_don,),
                ).fetchone()
                if first_row:
                    conn.execute(
                        "UPDATE don_phuc_vu_ban SET la_ban_chinh = 1 WHERE ma_don_ban = ?",
                        (first_row["ma_don_ban"],),
                    )

    def update_order_fields(self, ma_don: str, updates: dict) -> dict | None:
        if not updates:
            return self.get_order(ma_don)
        updates = {**updates, "updated_at": datetime.now(timezone.utc).isoformat()}
        cols = ", ".join(f"{k} = ?" for k in updates)
        vals = list(updates.values()) + [ma_don]
        with self._connect() as conn:
            conn.execute(f"UPDATE don_phuc_vu SET {cols} WHERE ma_don = ?", vals)
            if updates.get("trang_thai") in {OrderStatus.DA_THANH_TOAN.value, OrderStatus.DA_HUY.value}:
                conn.execute(
                    """
                    UPDATE don_phuc_vu_ban
                    SET dang_phuc_vu = 0, thoi_gian_roi = COALESCE(thoi_gian_roi, ?)
                    WHERE ma_don = ? AND dang_phuc_vu = 1
                    """,
                    (updates["updated_at"], ma_don),
                )
        return self.get_order(ma_don)

    # =========================================================================
    # Chi tiết order theo đợt
    # =========================================================================
    def add_order_items(self, ma_don: str, dot_goi: int, items: list[dict], nguoi_goi: str | None) -> list[dict]:
        now_iso = datetime.now(timezone.utc).isoformat()
        inserted_ids: list[str] = []
        with self._connect() as conn:
            for item in items:
                ct_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO chi_tiet_order (
                        ma_chi_tiet, ma_don, ma_mon, ten_mon_snapshot, don_vi_tinh_snapshot,
                        tram_che_bien, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, ghi_chu,
                        trang_thai, nguoi_goi, thoi_gian_goi, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'CHO_CHE_BIEN', ?, ?, ?)
                    """,
                    (
                        ct_id,
                        ma_don,
                        str(item["ma_mon"]),
                        item["ten_mon_snapshot"],
                        item["don_vi_tinh_snapshot"],
                        item["tram_che_bien"],
                        dot_goi,
                        int(item["so_luong"]),
                        int(item["don_gia_tai_thoi_diem_goi"]),
                        item.get("ghi_chu"),
                        nguoi_goi,
                        now_iso,
                        now_iso,
                    ),
                )
                inserted_ids.append(ct_id)
            conn.execute(
                "UPDATE don_phuc_vu SET dot_hien_tai = MAX(dot_hien_tai, ?), updated_at = ? WHERE ma_don = ?",
                (dot_goi, now_iso, ma_don),
            )
        return [self.get_order_item(cid) for cid in inserted_ids]

    def list_order_items(self, ma_don: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT ct.*, nv.ho_ten AS ten_nguoi_duyet_huy
                FROM chi_tiet_order ct
                LEFT JOIN nhan_vien nv ON nv.ma_nv = ct.nguoi_duyet_huy
                WHERE ct.ma_don = ?
                ORDER BY ct.dot_goi ASC, ct.thoi_gian_goi ASC, ct.ma_chi_tiet ASC
                """,
                (ma_don,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_order_item(self, ma_chi_tiet: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT ct.*, nv.ho_ten AS ten_nguoi_duyet_huy
                FROM chi_tiet_order ct
                LEFT JOIN nhan_vien nv ON nv.ma_nv = ct.nguoi_duyet_huy
                WHERE ct.ma_chi_tiet = ?
                """,
                (ma_chi_tiet,),
            ).fetchone()
            return dict(row) if row else None

    def update_order_item(self, ma_chi_tiet: str, updates: dict) -> dict | None:
        updates = {**updates, "updated_at": datetime.now(timezone.utc).isoformat()}
        cols = ", ".join(f"{k} = ?" for k in updates)
        vals = list(updates.values()) + [ma_chi_tiet]
        with self._connect() as conn:
            conn.execute(f"UPDATE chi_tiet_order SET {cols} WHERE ma_chi_tiet = ?", vals)
        return self.get_order_item(ma_chi_tiet)

    def clone_item_to_order(self, source_item: dict, target_ma_don: str, so_luong: int, dot_goi: int) -> dict:
        now_iso = datetime.now(timezone.utc).isoformat()
        new_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chi_tiet_order (
                    ma_chi_tiet, ma_don, ma_mon, ten_mon_snapshot, don_vi_tinh_snapshot,
                    tram_che_bien, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, ghi_chu,
                    trang_thai, nguoi_goi, thoi_gian_goi, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id,
                    target_ma_don,
                    source_item["ma_mon"],
                    source_item["ten_mon_snapshot"],
                    source_item["don_vi_tinh_snapshot"],
                    source_item["tram_che_bien"],
                    dot_goi,
                    so_luong,
                    int(source_item["don_gia_tai_thoi_diem_goi"]),
                    source_item.get("ghi_chu"),
                    source_item["trang_thai"],
                    source_item.get("nguoi_goi"),
                    source_item["thoi_gian_goi"],
                    now_iso,
                ),
            )
        return self.get_order_item(new_id)

    def move_item_to_order(self, ma_chi_tiet: str, target_ma_don: str, new_dot_goi: int | None = None) -> dict | None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            if new_dot_goi is not None:
                conn.execute(
                    "UPDATE chi_tiet_order SET ma_don = ?, dot_goi = ?, updated_at = ? WHERE ma_chi_tiet = ?",
                    (target_ma_don, new_dot_goi, now_iso, ma_chi_tiet),
                )
            else:
                conn.execute(
                    "UPDATE chi_tiet_order SET ma_don = ?, updated_at = ? WHERE ma_chi_tiet = ?",
                    (target_ma_don, now_iso, ma_chi_tiet),
                )
        return self.get_order_item(ma_chi_tiet)

    # =========================================================================
    # Nhật ký biến động bàn (lich_su_ban)
    # =========================================================================
    def add_table_history(
        self,
        *,
        loai_bien_dong: TableEventType,
        ma_don_nguon: str,
        ma_don_dich: str | None = None,
        ma_ban_nguon: str | None = None,
        ma_ban_dich: str | None = None,
        nguoi_thuc_hien: str | None = None,
        chi_tiet: str | None = None,
    ) -> dict:
        ls_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lich_su_ban (
                    ma_lich_su, loai_bien_dong, ma_don_nguon, ma_don_dich,
                    ma_ban_nguon, ma_ban_dich, nguoi_thuc_hien, chi_tiet, thoi_gian
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ls_id,
                    loai_bien_dong.value,
                    ma_don_nguon,
                    ma_don_dich,
                    ma_ban_nguon,
                    ma_ban_dich,
                    nguoi_thuc_hien,
                    chi_tiet,
                    now_iso,
                ),
            )
            row = conn.execute(
                """
                SELECT ls.*, b1.so_ban AS so_ban_nguon, b2.so_ban AS so_ban_dich, nv.ho_ten AS ten_nguoi_thuc_hien
                FROM lich_su_ban ls
                LEFT JOIN ban b1 ON b1.ma_ban = ls.ma_ban_nguon
                LEFT JOIN ban b2 ON b2.ma_ban = ls.ma_ban_dich
                LEFT JOIN nhan_vien nv ON nv.ma_nv = ls.nguoi_thuc_hien
                WHERE ls.ma_lich_su = ?
                """,
                (ls_id,),
            ).fetchone()
            return dict(row)

    def list_table_history(self, ma_don: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT ls.*, b1.so_ban AS so_ban_nguon, b2.so_ban AS so_ban_dich, nv.ho_ten AS ten_nguoi_thuc_hien
                FROM lich_su_ban ls
                LEFT JOIN ban b1 ON b1.ma_ban = ls.ma_ban_nguon
                LEFT JOIN ban b2 ON b2.ma_ban = ls.ma_ban_dich
                LEFT JOIN nhan_vien nv ON nv.ma_nv = ls.nguoi_thuc_hien
                WHERE ls.ma_don_nguon = ? OR ls.ma_don_dich = ?
                ORDER BY ls.thoi_gian DESC
                """,
                (ma_don, ma_don),
            ).fetchall()
            return [dict(r) for r in rows]


class SupabaseM2Repository:
    """Repository kết nối Supabase Cloud PostgreSQL cho Module 2."""

    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        from supabase import create_client

        self._client = create_client(supabase_url, service_role_key)

    def _staff_map(self) -> dict[str, str]:
        res = self._client.table("nhan_vien").select("ma_nv,ho_ten").execute()
        return {r["ma_nv"]: r["ho_ten"] for r in (res.data or [])}

    def list_menu_catalog(self, include_unavailable: bool = True) -> list[dict]:
        cats = self._client.table("danh_muc_mon").select("*").eq("trang_thai", True).order("thu_tu").execute().data or []
        cat_map = {c["ma_danh_muc"]: c for c in cats}
        query = self._client.table("mon_an").select("*").order("ma_mon_code")
        if not include_unavailable:
            query = query.eq("con_mon", True)
        items = query.execute().data or []
        out: list[dict] = []
        for m in items:
            cat = cat_map.get(m["ma_danh_muc"])
            if not cat:
                continue
            out.append(
                {
                    **m,
                    "ten_danh_muc": cat["ten_danh_muc"],
                    "tram_che_bien": cat["tram_che_bien"],
                }
            )
        return out

    def get_menu_item_snapshot(self, ma_mon: str) -> dict | None:
        res = self._client.table("mon_an").select("*").eq("ma_mon", ma_mon).limit(1).execute()
        if not res.data:
            return None
        m = res.data[0]
        cat_res = self._client.table("danh_muc_mon").select("*").eq("ma_danh_muc", m["ma_danh_muc"]).limit(1).execute()
        cat = cat_res.data[0] if cat_res.data else {"ten_danh_muc": "Khác", "tram_che_bien": StationType.BEP_NONG.value}
        return {**m, "ten_danh_muc": cat["ten_danh_muc"], "tram_che_bien": cat["tram_che_bien"]}

    def dispatch_kds_tickets(self, ma_don: str, items: list[dict]) -> list[dict]:
        created: list[dict] = []
        for it in items:
            exists = (
                self._client.table("phieu_che_bien")
                .select("*")
                .eq("ma_chi_tiet", str(it["ma_chi_tiet"]))
                .limit(1)
                .execute()
            )
            if exists.data:
                created.append(exists.data[0])
                continue
            snap = self.get_menu_item_snapshot(str(it["ma_mon"]))
            if not snap:
                continue
            if snap.get("so_luong_con_lai") is not None:
                new_stock = max(0, int(snap["so_luong_con_lai"]) - int(it["so_luong"]))
                self._client.table("mon_an").update({"so_luong_con_lai": new_stock}).eq("ma_mon", str(it["ma_mon"])).execute()
            res = (
                self._client.table("phieu_che_bien")
                .insert(
                    {
                        "ma_don": ma_don,
                        "ma_chi_tiet": str(it["ma_chi_tiet"]),
                        "ma_mon": str(it["ma_mon"]),
                        "so_ban": str(it["so_ban"]),
                        "dot_goi": int(it["dot_goi"]),
                        "so_luong": int(it["so_luong"]),
                        "ghi_chu": it.get("ghi_chu"),
                        "tram_che_bien": snap["tram_che_bien"],
                        "trang_thai": KdsStatus.CHO_CHE_BIEN.value,
                    }
                )
                .execute()
            )
            if res.data:
                created.append(res.data[0])
        return created

    def list_kds_tickets_for_order(self, ma_don: str) -> list[dict]:
        res = self._client.table("phieu_che_bien").select("*").eq("ma_don", ma_don).order("dot_goi").execute()
        return res.data or []

    def sync_kds_ticket_for_item(
        self,
        ma_chi_tiet: str,
        *,
        so_luong: int | None = None,
        ghi_chu: str | None = None,
        trang_thai: str | None = None,
        so_ban: str | None = None,
        ma_don: str | None = None,
    ) -> None:
        payload: dict = {}
        if so_luong is not None:
            payload["so_luong"] = so_luong
        if ghi_chu is not None:
            payload["ghi_chu"] = ghi_chu
        if trang_thai is not None:
            payload["trang_thai"] = trang_thai
        if so_ban is not None:
            payload["so_ban"] = so_ban
        if ma_don is not None:
            payload["ma_don"] = ma_don
        if payload:
            self._client.table("phieu_che_bien").update(payload).eq("ma_chi_tiet", ma_chi_tiet).execute()

    def get_table_info(self, ma_ban: str) -> dict | None:
        res = self._client.table("ban").select("*").eq("ma_ban", ma_ban).limit(1).execute()
        if not res.data:
            return None
        b = res.data[0]
        kv = self._client.table("khu_vuc").select("ten_khu_vuc").eq("ma_khu_vuc", b["ma_khu_vuc"]).limit(1).execute()
        b["ten_khu_vuc"] = kv.data[0]["ten_khu_vuc"] if kv.data else None
        return b

    def get_active_order_for_table(self, ma_ban: str) -> dict | None:
        res = (
            self._client.table("don_phuc_vu_ban")
            .select("ma_don")
            .eq("ma_ban", ma_ban)
            .eq("dang_phuc_vu", True)
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        return self.get_order(res.data[0]["ma_don"])

    def next_order_code(self) -> str:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        prefix = f"DPV-{today}-"
        res = self._client.table("don_phuc_vu").select("ma_don_code").like("ma_don_code", f"{prefix}%").execute()
        return f"{prefix}{len(res.data or []) + 1:03d}"

    def create_order(
        self,
        *,
        ma_nv: str | None,
        ma_ban_ids: list[str],
        so_khach: int,
        ma_dat_ban: str | None = None,
        ghi_chu: str | None = None,
        trang_thai: OrderStatus = OrderStatus.DANG_MO,
        don_goc_id: str | None = None,
        dot_hien_tai: int = 0,
    ) -> dict:
        code = self.next_order_code()
        res = (
            self._client.table("don_phuc_vu")
            .insert(
                {
                    "ma_don_code": code,
                    "ma_nv": ma_nv,
                    "ma_dat_ban": ma_dat_ban,
                    "so_khach": so_khach,
                    "dot_hien_tai": dot_hien_tai,
                    "trang_thai": trang_thai.value,
                    "don_goc_id": don_goc_id,
                    "ghi_chu": ghi_chu,
                }
            )
            .execute()
        )
        ma_don = res.data[0]["ma_don"]
        for idx, ban_id in enumerate(ma_ban_ids):
            self._client.table("don_phuc_vu_ban").insert(
                {"ma_don": ma_don, "ma_ban": ban_id, "la_ban_chinh": idx == 0, "dang_phuc_vu": True}
            ).execute()
        return self.get_order(ma_don)

    def get_order(self, ma_don: str) -> dict | None:
        res = self._client.table("don_phuc_vu").select("*").eq("ma_don", ma_don).limit(1).execute()
        if not res.data:
            return None
        row = res.data[0]
        staff = self._staff_map()
        row["ten_nhan_vien"] = staff.get(row.get("ma_nv"))
        return row

    def list_orders(self, trang_thai: OrderStatus | None = None, include_closed: bool = False) -> list[dict]:
        query = self._client.table("don_phuc_vu").select("*").order("thoi_gian_mo", desc=True)
        if trang_thai is not None:
            query = query.eq("trang_thai", trang_thai.value)
        elif not include_closed:
            query = query.in_("trang_thai", [OrderStatus.DANG_MO.value, OrderStatus.CHO_THANH_TOAN.value])
        rows = query.execute().data or []
        staff = self._staff_map()
        for r in rows:
            r["ten_nhan_vien"] = staff.get(r.get("ma_nv"))
        return rows

    def list_order_tables(self, ma_don: str, only_active: bool = True) -> list[dict]:
        q = self._client.table("don_phuc_vu_ban").select("*").eq("ma_don", ma_don)
        if only_active:
            q = q.eq("dang_phuc_vu", True)
        links = q.execute().data or []
        out: list[dict] = []
        for lk in links:
            b = self.get_table_info(lk["ma_ban"])
            if not b:
                continue
            out.append(
                {
                    **lk,
                    "so_ban": b["so_ban"],
                    "suc_chua": b["suc_chua"],
                    "trang_thai_ban": b["trang_thai"],
                    "ten_khu_vuc": b.get("ten_khu_vuc"),
                }
            )
        return sorted(out, key=lambda x: (not x["la_ban_chinh"], x["so_ban"]))

    def attach_table_to_order(self, ma_don: str, ma_ban: str, *, la_ban_chinh: bool = False) -> None:
        self._client.table("don_phuc_vu_ban").insert(
            {"ma_don": ma_don, "ma_ban": ma_ban, "la_ban_chinh": la_ban_chinh, "dang_phuc_vu": True}
        ).execute()

    def detach_table_from_order(self, ma_don: str, ma_ban: str) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        (
            self._client.table("don_phuc_vu_ban")
            .update({"dang_phuc_vu": False, "thoi_gian_roi": now_iso})
            .eq("ma_don", ma_don)
            .eq("ma_ban", ma_ban)
            .eq("dang_phuc_vu", True)
            .execute()
        )

    def ensure_primary_table(self, ma_don: str) -> None:
        links = self.list_order_tables(ma_don, only_active=True)
        if links and not any(x["la_ban_chinh"] for x in links):
            self._client.table("don_phuc_vu_ban").update({"la_ban_chinh": True}).eq(
                "ma_don_ban", links[0]["ma_don_ban"]
            ).execute()

    def update_order_fields(self, ma_don: str, updates: dict) -> dict | None:
        if updates:
            self._client.table("don_phuc_vu").update(updates).eq("ma_don", ma_don).execute()
        return self.get_order(ma_don)

    def add_order_items(self, ma_don: str, dot_goi: int, items: list[dict], nguoi_goi: str | None) -> list[dict]:
        rows_to_insert = [
            {
                "ma_don": ma_don,
                "ma_mon": str(it["ma_mon"]),
                "ten_mon_snapshot": it["ten_mon_snapshot"],
                "don_vi_tinh_snapshot": it["don_vi_tinh_snapshot"],
                "tram_che_bien": it["tram_che_bien"],
                "dot_goi": dot_goi,
                "so_luong": int(it["so_luong"]),
                "don_gia_tai_thoi_diem_goi": int(it["don_gia_tai_thoi_diem_goi"]),
                "ghi_chu": it.get("ghi_chu"),
                "trang_thai": KdsStatus.CHO_CHE_BIEN.value,
                "nguoi_goi": nguoi_goi,
            }
            for it in items
        ]
        res = self._client.table("chi_tiet_order").insert(rows_to_insert).execute()
        order = self.get_order(ma_don)
        if order and dot_goi > int(order["dot_hien_tai"]):
            self.update_order_fields(ma_don, {"dot_hien_tai": dot_goi})
        return res.data or []

    def list_order_items(self, ma_don: str) -> list[dict]:
        res = (
            self._client.table("chi_tiet_order")
            .select("*")
            .eq("ma_don", ma_don)
            .order("dot_goi")
            .order("thoi_gian_goi")
            .execute()
        )
        staff = self._staff_map()
        rows = res.data or []
        for r in rows:
            r["ten_nguoi_duyet_huy"] = staff.get(r.get("nguoi_duyet_huy"))
        return rows

    def get_order_item(self, ma_chi_tiet: str) -> dict | None:
        res = self._client.table("chi_tiet_order").select("*").eq("ma_chi_tiet", ma_chi_tiet).limit(1).execute()
        if not res.data:
            return None
        row = res.data[0]
        staff = self._staff_map()
        row["ten_nguoi_duyet_huy"] = staff.get(row.get("nguoi_duyet_huy"))
        return row

    def update_order_item(self, ma_chi_tiet: str, updates: dict) -> dict | None:
        self._client.table("chi_tiet_order").update(updates).eq("ma_chi_tiet", ma_chi_tiet).execute()
        return self.get_order_item(ma_chi_tiet)

    def clone_item_to_order(self, source_item: dict, target_ma_don: str, so_luong: int, dot_goi: int) -> dict:
        res = (
            self._client.table("chi_tiet_order")
            .insert(
                {
                    "ma_don": target_ma_don,
                    "ma_mon": source_item["ma_mon"],
                    "ten_mon_snapshot": source_item["ten_mon_snapshot"],
                    "don_vi_tinh_snapshot": source_item["don_vi_tinh_snapshot"],
                    "tram_che_bien": source_item["tram_che_bien"],
                    "dot_goi": dot_goi,
                    "so_luong": so_luong,
                    "don_gia_tai_thoi_diem_goi": int(source_item["don_gia_tai_thoi_diem_goi"]),
                    "ghi_chu": source_item.get("ghi_chu"),
                    "trang_thai": source_item["trang_thai"],
                    "nguoi_goi": source_item.get("nguoi_goi"),
                }
            )
            .execute()
        )
        return self.get_order_item(res.data[0]["ma_chi_tiet"])

    def move_item_to_order(self, ma_chi_tiet: str, target_ma_don: str, new_dot_goi: int | None = None) -> dict | None:
        payload: dict = {"ma_don": target_ma_don}
        if new_dot_goi is not None:
            payload["dot_goi"] = new_dot_goi
        self._client.table("chi_tiet_order").update(payload).eq("ma_chi_tiet", ma_chi_tiet).execute()
        return self.get_order_item(ma_chi_tiet)

    def add_table_history(
        self,
        *,
        loai_bien_dong: TableEventType,
        ma_don_nguon: str,
        ma_don_dich: str | None = None,
        ma_ban_nguon: str | None = None,
        ma_ban_dich: str | None = None,
        nguoi_thuc_hien: str | None = None,
        chi_tiet: str | None = None,
    ) -> dict:
        res = (
            self._client.table("lich_su_ban")
            .insert(
                {
                    "loai_bien_dong": loai_bien_dong.value,
                    "ma_don_nguon": ma_don_nguon,
                    "ma_don_dich": ma_don_dich,
                    "ma_ban_nguon": ma_ban_nguon,
                    "ma_ban_dich": ma_ban_dich,
                    "nguoi_thuc_hien": nguoi_thuc_hien,
                    "chi_tiet": chi_tiet,
                }
            )
            .execute()
        )
        return res.data[0]

    def list_table_history(self, ma_don: str) -> list[dict]:
        res = (
            self._client.table("lich_su_ban")
            .select("*")
            .or_(f"ma_don_nguon.eq.{ma_don},ma_don_dich.eq.{ma_don}")
            .order("thoi_gian", desc=True)
            .execute()
        )
        rows = res.data or []
        staff = self._staff_map()
        tables = {b["ma_ban"]: b["so_ban"] for b in (self._client.table("ban").select("ma_ban,so_ban").execute().data or [])}
        for r in rows:
            r["so_ban_nguon"] = tables.get(r.get("ma_ban_nguon"))
            r["so_ban_dich"] = tables.get(r.get("ma_ban_dich"))
            r["ten_nguoi_thuc_hien"] = staff.get(r.get("nguoi_thuc_hien"))
        return rows
