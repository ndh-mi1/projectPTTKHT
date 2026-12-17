"""Tầng Repository (SQLite local & Supabase PostgreSQL) cho Module 3 (Gói C)."""

from contextlib import contextmanager
from datetime import datetime, timezone
import sqlite3
from typing import Iterator, Protocol
import uuid


class IMenuKdsRepository(Protocol):
    """Interface kho dữ liệu M3 để tách Service khỏi cơ chế lưu trữ."""

    def list_categories(self, active_only: bool = False) -> list[dict]: ...
    def get_category(self, ma_danh_muc: str) -> dict | None: ...
    def get_category_by_name(self, ten_danh_muc: str) -> dict | None: ...
    def create_category(self, data: dict) -> dict: ...
    def update_category(self, ma_danh_muc: str, fields: dict) -> dict | None: ...
    def count_items_in_category(self, ma_danh_muc: str) -> int: ...
    def delete_category(self, ma_danh_muc: str) -> bool: ...

    def list_items(
        self,
        *,
        ma_danh_muc: str | None = None,
        tram_che_bien: str | None = None,
        con_mon: bool | None = None,
        q: str | None = None,
    ) -> list[dict]: ...
    def get_item(self, ma_mon: str) -> dict | None: ...
    def get_item_by_code(self, ma_mon_code: str) -> dict | None: ...
    def create_item(self, data: dict) -> dict: ...
    def update_item(self, ma_mon: str, fields: dict) -> dict | None: ...
    def count_tickets_for_item(self, ma_mon: str) -> int: ...
    def delete_item(self, ma_mon: str) -> bool: ...

    def list_tickets(
        self,
        *,
        station: str | None = None,
        trang_thai: str | None = None,
        include_completed: bool = False,
    ) -> list[dict]: ...
    def get_ticket(self, ma_phieu: str) -> dict | None: ...
    def get_ticket_by_order_item(self, ma_chi_tiet: str) -> dict | None: ...
    def create_ticket(self, data: dict) -> dict: ...
    def update_ticket_status(
        self, ma_phieu: str, trang_thai: str, nguoi_xu_ly: str | None
    ) -> dict | None: ...
    def mark_item_out_of_stock(self, ma_mon: str) -> None: ...
    def sync_order_item_status(self, ma_chi_tiet: str, trang_thai: str) -> None: ...


class LocalSQLiteM3Repository:
    """Repository SQLite cho Module 3 (chạy demo local & pytest offline)."""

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
                CREATE TABLE IF NOT EXISTS danh_muc_mon (
                    ma_danh_muc     TEXT PRIMARY KEY,
                    ten_danh_muc    TEXT NOT NULL UNIQUE,
                    tram_che_bien   TEXT NOT NULL CHECK (tram_che_bien IN ('QUAY_BIA', 'BEP_NONG')),
                    thu_tu          INTEGER NOT NULL DEFAULT 1 CHECK (thu_tu >= 1),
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
                    so_luong_con_lai    INTEGER NULL CHECK (so_luong_con_lai >= 0),
                    mo_ta               TEXT,
                    created_at          TEXT NOT NULL,
                    updated_at          TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS phieu_che_bien (
                    ma_phieu            TEXT PRIMARY KEY,
                    ma_don              TEXT NOT NULL,
                    ma_chi_tiet         TEXT NOT NULL UNIQUE,
                    ma_mon              TEXT NOT NULL REFERENCES mon_an(ma_mon) ON DELETE RESTRICT,
                    so_ban              TEXT NOT NULL,
                    dot_goi             INTEGER NOT NULL DEFAULT 1 CHECK (dot_goi >= 1),
                    so_luong            INTEGER NOT NULL CHECK (so_luong > 0),
                    ghi_chu             TEXT,
                    tram_che_bien       TEXT NOT NULL CHECK (tram_che_bien IN ('QUAY_BIA', 'BEP_NONG')),
                    trang_thai          TEXT NOT NULL DEFAULT 'CHO_CHE_BIEN' CHECK (
                        trang_thai IN ('CHO_CHE_BIEN', 'DANG_LAM', 'DA_RA_MON', 'DA_HUY', 'HET_MON')
                    ),
                    nguoi_xu_ly         TEXT NULL,
                    thoi_gian_tao       TEXT NOT NULL,
                    thoi_gian_cap_nhat  TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_mon_an_danh_muc_con_mon
                    ON mon_an(ma_danh_muc, con_mon);
                CREATE INDEX IF NOT EXISTS idx_phieu_kds_tram_trang_thai
                    ON phieu_che_bien(tram_che_bien, trang_thai, thoi_gian_tao);
                CREATE INDEX IF NOT EXISTS idx_phieu_kds_ma_don
                    ON phieu_che_bien(ma_don);
                """
            )
            self._seed_menu_if_empty(conn)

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

    @staticmethod
    def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        ).fetchone()
        return row is not None

    @staticmethod
    def _row_to_category(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["trang_thai"] = bool(d["trang_thai"])
        return d

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["con_mon"] = bool(d["con_mon"])
        d["don_gia"] = int(d["don_gia"])
        return d

    @staticmethod
    def _row_to_ticket(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["mon_da_het"] = not bool(d.pop("item_con_mon", 1))
        return d

    # --- Categories ---
    def list_categories(self, active_only: bool = False) -> list[dict]:
        sql = "SELECT * FROM danh_muc_mon"
        if active_only:
            sql += " WHERE trang_thai = 1"
        sql += " ORDER BY thu_tu ASC, ten_danh_muc ASC"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_category(r) for r in rows]

    def get_category(self, ma_danh_muc: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM danh_muc_mon WHERE ma_danh_muc = ?", (ma_danh_muc,)
            ).fetchone()
        return self._row_to_category(row) if row else None

    def get_category_by_name(self, ten_danh_muc: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM danh_muc_mon WHERE lower(ten_danh_muc) = lower(?)",
                (ten_danh_muc.strip(),),
            ).fetchone()
        return self._row_to_category(row) if row else None

    def create_category(self, data: dict) -> dict:
        cat_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO danh_muc_mon (ma_danh_muc, ten_danh_muc, tram_che_bien, thu_tu, trang_thai, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cat_id,
                    data["ten_danh_muc"],
                    data["tram_che_bien"],
                    int(data["thu_tu"]),
                    1 if data.get("trang_thai", True) else 0,
                    now_iso,
                ),
            )
        return self.get_category(cat_id)  # type: ignore[return-value]

    def update_category(self, ma_danh_muc: str, fields: dict) -> dict | None:
        if not fields:
            return self.get_category(ma_danh_muc)
        params: list = []
        sets: list[str] = []
        for k, v in fields.items():
            sets.append(f"{k} = ?")
            params.append((1 if v else 0) if k == "trang_thai" else v)
        params.append(ma_danh_muc)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE danh_muc_mon SET {', '.join(sets)} WHERE ma_danh_muc = ?",
                params,
            )
        return self.get_category(ma_danh_muc)

    def count_items_in_category(self, ma_danh_muc: str) -> int:
        with self._connect() as conn:
            return int(
                conn.execute(
                    "SELECT COUNT(*) FROM mon_an WHERE ma_danh_muc = ?", (ma_danh_muc,)
                ).fetchone()[0]
            )

    def delete_category(self, ma_danh_muc: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM danh_muc_mon WHERE ma_danh_muc = ?", (ma_danh_muc,)
            )
        return cur.rowcount > 0

    # --- Menu Items ---
    _ITEM_SELECT = """
        SELECT m.*, dm.ten_danh_muc, dm.tram_che_bien
        FROM mon_an m
        JOIN danh_muc_mon dm ON dm.ma_danh_muc = m.ma_danh_muc
    """

    def list_items(
        self,
        *,
        ma_danh_muc: str | None = None,
        tram_che_bien: str | None = None,
        con_mon: bool | None = None,
        q: str | None = None,
    ) -> list[dict]:
        clauses: list[str] = []
        params: list = []
        if ma_danh_muc:
            clauses.append("m.ma_danh_muc = ?")
            params.append(ma_danh_muc)
        if tram_che_bien:
            clauses.append("dm.tram_che_bien = ?")
            params.append(tram_che_bien)
        if con_mon is not None:
            clauses.append("m.con_mon = ?")
            params.append(1 if con_mon else 0)
        if q and q.strip():
            clauses.append("(lower(m.ten_mon) LIKE ? OR lower(m.ma_mon_code) LIKE ?)")
            pattern = f"%{q.strip().lower()}%"
            params.extend([pattern, pattern])

        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"{self._ITEM_SELECT}{where} ORDER BY dm.thu_tu ASC, m.ma_mon_code ASC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_item(r) for r in rows]

    def get_item(self, ma_mon: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                f"{self._ITEM_SELECT} WHERE m.ma_mon = ?", (ma_mon,)
            ).fetchone()
        return self._row_to_item(row) if row else None

    def get_item_by_code(self, ma_mon_code: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                f"{self._ITEM_SELECT} WHERE upper(m.ma_mon_code) = upper(?)",
                (ma_mon_code.strip(),),
            ).fetchone()
        return self._row_to_item(row) if row else None

    def create_item(self, data: dict) -> dict:
        item_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        stock = data.get("so_luong_con_lai")
        con_mon = False if stock == 0 else bool(data.get("con_mon", True))
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO mon_an (
                    ma_mon, ma_mon_code, ten_mon, ma_danh_muc, don_vi_tinh,
                    don_gia, con_mon, so_luong_con_lai, mo_ta, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    data["ma_mon_code"],
                    data["ten_mon"],
                    data["ma_danh_muc"],
                    data["don_vi_tinh"],
                    int(data["don_gia"]),
                    1 if con_mon else 0,
                    stock,
                    data.get("mo_ta"),
                    now_iso,
                    now_iso,
                ),
            )
        return self.get_item(item_id)  # type: ignore[return-value]

    def update_item(self, ma_mon: str, fields: dict) -> dict | None:
        if not fields:
            return self.get_item(ma_mon)
        now_iso = datetime.now(timezone.utc).isoformat()
        sets: list[str] = ["updated_at = ?"]
        params: list = [now_iso]
        for k, v in fields.items():
            sets.append(f"{k} = ?")
            params.append((1 if v else 0) if k == "con_mon" else v)
        params.append(ma_mon)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE mon_an SET {', '.join(sets)} WHERE ma_mon = ?",
                params,
            )
        return self.get_item(ma_mon)

    def count_tickets_for_item(self, ma_mon: str) -> int:
        with self._connect() as conn:
            return int(
                conn.execute(
                    "SELECT COUNT(*) FROM phieu_che_bien WHERE ma_mon = ?", (ma_mon,)
                ).fetchone()[0]
            )

    def delete_item(self, ma_mon: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM mon_an WHERE ma_mon = ?", (ma_mon,))
        return cur.rowcount > 0

    # --- KDS Tickets ---
    def _ticket_select(self, conn: sqlite3.Connection) -> str:
        if self._table_exists(conn, "nhan_vien"):
            return """
                SELECT p.*, m.ten_mon, m.don_vi_tinh, m.con_mon AS item_con_mon,
                       nv.ho_ten AS ten_nguoi_xu_ly
                FROM phieu_che_bien p
                JOIN mon_an m ON m.ma_mon = p.ma_mon
                LEFT JOIN nhan_vien nv ON nv.ma_nv = p.nguoi_xu_ly
            """
        return """
            SELECT p.*, m.ten_mon, m.don_vi_tinh, m.con_mon AS item_con_mon,
                   NULL AS ten_nguoi_xu_ly
            FROM phieu_che_bien p
            JOIN mon_an m ON m.ma_mon = p.ma_mon
        """

    def list_tickets(
        self,
        *,
        station: str | None = None,
        trang_thai: str | None = None,
        include_completed: bool = False,
    ) -> list[dict]:
        clauses: list[str] = []
        params: list = []
        if station:
            clauses.append("p.tram_che_bien = ?")
            params.append(station)
        if trang_thai:
            clauses.append("p.trang_thai = ?")
            params.append(trang_thai)
        elif not include_completed:
            clauses.append("p.trang_thai IN ('CHO_CHE_BIEN', 'DANG_LAM')")

        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            sql = f"{self._ticket_select(conn)}{where} ORDER BY p.thoi_gian_tao ASC, p.dot_goi ASC"
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_ticket(r) for r in rows]

    def get_ticket(self, ma_phieu: str) -> dict | None:
        with self._connect() as conn:
            sql = f"{self._ticket_select(conn)} WHERE p.ma_phieu = ?"
            row = conn.execute(sql, (ma_phieu,)).fetchone()
        return self._row_to_ticket(row) if row else None

    def get_ticket_by_order_item(self, ma_chi_tiet: str) -> dict | None:
        with self._connect() as conn:
            sql = f"{self._ticket_select(conn)} WHERE p.ma_chi_tiet = ?"
            row = conn.execute(sql, (ma_chi_tiet,)).fetchone()
        return self._row_to_ticket(row) if row else None

    def create_ticket(self, data: dict) -> dict:
        ma_phieu = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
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
                    data["ma_don"],
                    data["ma_chi_tiet"],
                    data["ma_mon"],
                    data["so_ban"],
                    int(data["dot_goi"]),
                    int(data["so_luong"]),
                    data.get("ghi_chu"),
                    data["tram_che_bien"],
                    now_iso,
                    now_iso,
                ),
            )
        return self.get_ticket(ma_phieu)  # type: ignore[return-value]

    def update_ticket_status(
        self, ma_phieu: str, trang_thai: str, nguoi_xu_ly: str | None
    ) -> dict | None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE phieu_che_bien
                SET trang_thai = ?,
                    nguoi_xu_ly = COALESCE(?, nguoi_xu_ly),
                    thoi_gian_cap_nhat = ?
                WHERE ma_phieu = ?
                """,
                (trang_thai, nguoi_xu_ly, now_iso, ma_phieu),
            )
        return self.get_ticket(ma_phieu)

    def mark_item_out_of_stock(self, ma_mon: str) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE mon_an SET con_mon = 0, updated_at = ? WHERE ma_mon = ?",
                (now_iso, ma_mon),
            )

    def sync_order_item_status(self, ma_chi_tiet: str, trang_thai: str) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            if not self._table_exists(conn, "chi_tiet_order"):
                return
            conn.execute(
                """
                UPDATE chi_tiet_order
                SET trang_thai = ?, updated_at = ?
                WHERE ma_chi_tiet = ? AND trang_thai != 'DA_HUY'
                """,
                (trang_thai, now_iso, ma_chi_tiet),
            )


class SupabaseM3Repository:
    """Repository kết nối Supabase Cloud PostgreSQL cho Module 3."""

    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        from supabase import create_client

        self._client = create_client(supabase_url, service_role_key)

    def _category_map(self) -> dict[str, dict]:
        rows = self._client.table("danh_muc_mon").select("*").order("thu_tu").execute().data or []
        return {r["ma_danh_muc"]: r for r in rows}

    def _staff_map(self) -> dict[str, str]:
        rows = self._client.table("nhan_vien").select("ma_nv,ho_ten").execute().data or []
        return {r["ma_nv"]: r["ho_ten"] for r in rows}

    def _enrich_item(self, row: dict, cat_map: dict[str, dict] | None = None) -> dict:
        cats = cat_map if cat_map is not None else self._category_map()
        cat = cats.get(row["ma_danh_muc"], {})
        return {
            **row,
            "don_gia": int(row["don_gia"]),
            "con_mon": bool(row["con_mon"]),
            "ten_danh_muc": cat.get("ten_danh_muc", "Khác"),
            "tram_che_bien": cat.get("tram_che_bien", "BEP_NONG"),
        }

    # --- Categories ---
    def list_categories(self, active_only: bool = False) -> list[dict]:
        q = self._client.table("danh_muc_mon").select("*").order("thu_tu")
        if active_only:
            q = q.eq("trang_thai", True)
        return q.execute().data or []

    def get_category(self, ma_danh_muc: str) -> dict | None:
        res = (
            self._client.table("danh_muc_mon")
            .select("*")
            .eq("ma_danh_muc", ma_danh_muc)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_category_by_name(self, ten_danh_muc: str) -> dict | None:
        res = (
            self._client.table("danh_muc_mon")
            .select("*")
            .ilike("ten_danh_muc", ten_danh_muc.strip())
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def create_category(self, data: dict) -> dict:
        res = self._client.table("danh_muc_mon").insert(data).execute()
        return res.data[0]

    def update_category(self, ma_danh_muc: str, fields: dict) -> dict | None:
        if fields:
            self._client.table("danh_muc_mon").update(fields).eq("ma_danh_muc", ma_danh_muc).execute()
        return self.get_category(ma_danh_muc)

    def count_items_in_category(self, ma_danh_muc: str) -> int:
        res = (
            self._client.table("mon_an")
            .select("ma_mon", count="exact")
            .eq("ma_danh_muc", ma_danh_muc)
            .execute()
        )
        return int(res.count or len(res.data or []))

    def delete_category(self, ma_danh_muc: str) -> bool:
        res = (
            self._client.table("danh_muc_mon").delete().eq("ma_danh_muc", ma_danh_muc).execute()
        )
        return bool(res.data)

    # --- Menu Items ---
    def list_items(
        self,
        *,
        ma_danh_muc: str | None = None,
        tram_che_bien: str | None = None,
        con_mon: bool | None = None,
        q: str | None = None,
    ) -> list[dict]:
        cat_map = self._category_map()
        query = self._client.table("mon_an").select("*").order("ma_mon_code")
        if ma_danh_muc:
            query = query.eq("ma_danh_muc", ma_danh_muc)
        if con_mon is not None:
            query = query.eq("con_mon", con_mon)
        rows = query.execute().data or []
        out: list[dict] = []
        keyword = q.strip().lower() if q else ""
        for r in rows:
            enriched = self._enrich_item(r, cat_map)
            if tram_che_bien and enriched["tram_che_bien"] != tram_che_bien:
                continue
            if keyword and keyword not in enriched["ten_mon"].lower() and keyword not in enriched["ma_mon_code"].lower():
                continue
            out.append(enriched)
        return out

    def get_item(self, ma_mon: str) -> dict | None:
        res = self._client.table("mon_an").select("*").eq("ma_mon", ma_mon).limit(1).execute()
        return self._enrich_item(res.data[0]) if res.data else None

    def get_item_by_code(self, ma_mon_code: str) -> dict | None:
        res = (
            self._client.table("mon_an")
            .select("*")
            .ilike("ma_mon_code", ma_mon_code.strip())
            .limit(1)
            .execute()
        )
        return self._enrich_item(res.data[0]) if res.data else None

    def create_item(self, data: dict) -> dict:
        payload = {**data}
        if payload.get("so_luong_con_lai") == 0:
            payload["con_mon"] = False
        res = self._client.table("mon_an").insert(payload).execute()
        return self._enrich_item(res.data[0])

    def update_item(self, ma_mon: str, fields: dict) -> dict | None:
        if fields:
            self._client.table("mon_an").update(fields).eq("ma_mon", ma_mon).execute()
        return self.get_item(ma_mon)

    def count_tickets_for_item(self, ma_mon: str) -> int:
        res = (
            self._client.table("phieu_che_bien")
            .select("ma_phieu", count="exact")
            .eq("ma_mon", ma_mon)
            .execute()
        )
        return int(res.count or len(res.data or []))

    def delete_item(self, ma_mon: str) -> bool:
        res = self._client.table("mon_an").delete().eq("ma_mon", ma_mon).execute()
        return bool(res.data)

    # --- KDS Tickets ---
    def _enrich_tickets(self, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        items = self._client.table("mon_an").select("ma_mon,ten_mon,don_vi_tinh,con_mon").execute().data or []
        item_map = {m["ma_mon"]: m for m in items}
        staff_map = self._staff_map()
        out: list[dict] = []
        for r in rows:
            m = item_map.get(r["ma_mon"], {})
            out.append(
                {
                    **r,
                    "ten_mon": m.get("ten_mon", "Món đã xóa"),
                    "don_vi_tinh": m.get("don_vi_tinh", "Phần"),
                    "mon_da_het": not bool(m.get("con_mon", True)),
                    "ten_nguoi_xu_ly": staff_map.get(r["nguoi_xu_ly"]) if r.get("nguoi_xu_ly") else None,
                }
            )
        return out

    def list_tickets(
        self,
        *,
        station: str | None = None,
        trang_thai: str | None = None,
        include_completed: bool = False,
    ) -> list[dict]:
        q = self._client.table("phieu_che_bien").select("*").order("thoi_gian_tao")
        if station:
            q = q.eq("tram_che_bien", station)
        if trang_thai:
            q = q.eq("trang_thai", trang_thai)
        elif not include_completed:
            q = q.in_("trang_thai", ["CHO_CHE_BIEN", "DANG_LAM"])
        return self._enrich_tickets(q.execute().data or [])

    def get_ticket(self, ma_phieu: str) -> dict | None:
        res = (
            self._client.table("phieu_che_bien")
            .select("*")
            .eq("ma_phieu", ma_phieu)
            .limit(1)
            .execute()
        )
        return self._enrich_tickets(res.data)[0] if res.data else None

    def get_ticket_by_order_item(self, ma_chi_tiet: str) -> dict | None:
        res = (
            self._client.table("phieu_che_bien")
            .select("*")
            .eq("ma_chi_tiet", ma_chi_tiet)
            .limit(1)
            .execute()
        )
        return self._enrich_tickets(res.data)[0] if res.data else None

    def create_ticket(self, data: dict) -> dict:
        res = self._client.table("phieu_che_bien").insert(data).execute()
        return self._enrich_tickets(res.data)[0]

    def update_ticket_status(
        self, ma_phieu: str, trang_thai: str, nguoi_xu_ly: str | None
    ) -> dict | None:
        fields: dict = {"trang_thai": trang_thai}
        if nguoi_xu_ly:
            fields["nguoi_xu_ly"] = nguoi_xu_ly
        self._client.table("phieu_che_bien").update(fields).eq("ma_phieu", ma_phieu).execute()
        return self.get_ticket(ma_phieu)

    def mark_item_out_of_stock(self, ma_mon: str) -> None:
        self._client.table("mon_an").update({"con_mon": False}).eq("ma_mon", ma_mon).execute()

    def sync_order_item_status(self, ma_chi_tiet: str, trang_thai: str) -> None:
        try:
            self._client.table("chi_tiet_order").update({"trang_thai": trang_thai}).eq(
                "ma_chi_tiet", ma_chi_tiet
            ).neq("trang_thai", "DA_HUY").execute()
        except Exception:
            # Best-effort nếu M2 chưa chạy hoặc test M3 độc lập
            pass
