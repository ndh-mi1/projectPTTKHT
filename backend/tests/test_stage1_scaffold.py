"""Kiểm thử khung dự án Giai đoạn 1 (FastAPI, OpenAPI 4 module, RBAC & SQL migrations)."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT_DIR = Path(__file__).resolve().parents[2]


def test_health_endpoint() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_all_four_modules_mounted_in_openapi() -> None:
    res = client.get("/openapi.json")
    assert res.status_code == 200
    paths = res.json()["paths"]
    assert "/api/v1/tables/health" in paths
    assert "/api/v1/reservations/health" in paths
    assert "/api/v1/orders/health" in paths
    assert "/api/v1/menu/health" in paths
    assert "/api/v1/kds/health" in paths
    assert "/api/v1/billing/health" in paths
    assert "/api/v1/reports/health" in paths


def test_protected_endpoints_require_auth() -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/staff/health").status_code == 401


def test_sql_migrations_exist_and_have_expected_objects() -> None:
    mig_dir = ROOT_DIR / "supabase" / "migrations"
    enum_sql = (mig_dir / "000_shared_enums.sql").read_text(encoding="utf-8")
    m1_sql = (mig_dir / "001_m1_tables_auth.sql").read_text(encoding="utf-8")

    for enum_name in [
        "user_role",
        "table_status",
        "reservation_status",
        "station_type",
        "order_status",
        "kds_status",
        "payment_method",
    ]:
        assert enum_name in enum_sql

    for obj_name in [
        "public.nhan_vien",
        "public.khu_vuc",
        "public.ban",
        "public.khach_hang",
        "public.dat_ban",
        "fn_m1_set_table_status",
        "fn_m1_expire_overdue_reservations",
    ]:
        assert obj_name in m1_sql
