"""Kiểm thử tự động toàn bộ Module 1 (UC01 Auth/Staff, UC02 Areas/Tables, UC03 Reservations)."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.modules.m1_tables_auth.repository import LocalSQLiteM1Repository
from app.modules.m1_tables_auth.router import get_m1_service
from app.modules.m1_tables_auth.service import M1TableAuthService
from app.proxies.supabase_auth_proxy import SupabaseAuthProxy


@pytest.fixture()
def m1_client(tmp_path: Path):
    settings = Settings(auth_mode="local", local_db_path=str(tmp_path / "m1_test.db"))
    repo = LocalSQLiteM1Repository(settings.local_db_path)
    proxy = SupabaseAuthProxy(
        settings=settings,
        local_hash_getter=repo.get_local_password_hash,
        local_hash_setter=repo.save_local_auth_user,
    )
    service = M1TableAuthService(repo=repo, auth_proxy=proxy, settings=settings)

    app.dependency_overrides[get_m1_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client, service
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, username: str, password: str = "123456") -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"ten_dang_nhap": username, "mat_khau": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_uc01_login_roles_lockout_and_rbac(m1_client) -> None:
    client, _ = m1_client

    # Đăng nhập đủ 4 vai trò + điều hướng mặc định đúng
    expected = [
        ("quanly01", "QUAN_LY", "/tables"),
        ("phucvu01", "PHUC_VU", "/tables"),
        ("thungan01", "THU_NGAN", "/tables"),
        ("bep01", "BEP_QUAY_BIA", "/kds"),
    ]
    for username, role, redirect in expected:
        res = client.post("/api/v1/auth/login", json={"ten_dang_nhap": username, "mat_khau": "123456"})
        assert res.status_code == 200
        body = res.json()
        assert body["redirect_to"] == redirect
        assert body["nhan_vien"]["vai_tro"] == role

    # Tài khoản bị vô hiệu hóa (nghiviec01) bị từ chối 403
    disabled = client.post("/api/v1/auth/login", json={"ten_dang_nhap": "nghiviec01", "mat_khau": "123456"})
    assert disabled.status_code == 403

    # Sai mật khẩu 5 lần liên tiếp -> khóa tạm 423
    for _ in range(4):
        bad = client.post("/api/v1/auth/login", json={"ten_dang_nhap": "phucvu01", "mat_khau": "sai"})
        assert bad.status_code == 401
    locked = client.post("/api/v1/auth/login", json={"ten_dang_nhap": "phucvu01", "mat_khau": "sai"})
    assert locked.status_code == 423

    # RBAC: THU_NGAN gọi /staff bị chặn 403 Forbidden; QUAN_LY gọi được 200 & CRUD nhân viên
    tn_headers = _login_headers(client, "thungan01")
    assert client.get("/api/v1/staff", headers=tn_headers).status_code == 403

    ql_headers = _login_headers(client, "quanly01")
    staff_list = client.get("/api/v1/staff", headers=ql_headers)
    assert staff_list.status_code == 200
    assert len(staff_list.json()) == 5

    # Quản lý tạo nhân viên mới -> đăng nhập được bằng tài khoản vừa tạo
    created = client.post(
        "/api/v1/staff",
        headers=ql_headers,
        json={
            "ho_ten": "Phạm Văn Mới",
            "ten_dang_nhap": "phucvu02",
            "mat_khau": "abc12345",
            "vai_tro": "PHUC_VU",
            "so_dien_thoai": "0911223344",
        },
    )
    assert created.status_code == 201
    new_login = client.post("/api/v1/auth/login", json={"ten_dang_nhap": "phucvu02", "mat_khau": "abc12345"})
    assert new_login.status_code == 200

    # Quản lý không được tự khóa chính mình (400)
    self_id = next(s["ma_nv"] for s in staff_list.json() if s["ten_dang_nhap"] == "quanly01")
    assert (
        client.patch(f"/api/v1/staff/{self_id}", headers=ql_headers, json={"trang_thai": False}).status_code == 400
    )


def test_uc02_areas_tables_crud_and_guards(m1_client) -> None:
    client, _ = m1_client
    ql_headers = _login_headers(client, "quanly01")
    pv_headers = _login_headers(client, "phucvu01")

    areas = client.get("/api/v1/areas", headers=pv_headers).json()
    assert len(areas) == 3

    # Tạo khu vực mới & bàn mới (PHUC_VU bị chặn 403, QUAN_LY thành công 201)
    area_payload = {"ten_khu_vuc": "Tầng 2 Ban công", "mo_ta": "Thoáng gió chiều", "thu_tu": 4}
    assert client.post("/api/v1/areas", headers=pv_headers, json=area_payload).status_code == 403
    new_area = client.post("/api/v1/areas", headers=ql_headers, json=area_payload)
    assert new_area.status_code == 201
    area_id = new_area.json()["ma_khu_vuc"]

    new_table = client.post(
        "/api/v1/tables",
        headers=ql_headers,
        json={"so_ban": "BC01", "suc_chua": 6, "ma_khu_vuc": area_id},
    )
    assert new_table.status_code == 201
    table_id = new_table.json()["ma_ban"]

    # Trùng số bàn -> 409 Conflict
    dup = client.post(
        "/api/v1/tables",
        headers=ql_headers,
        json={"so_ban": "BC01", "suc_chua": 4, "ma_khu_vuc": area_id},
    )
    assert dup.status_code == 409

    # Cập nhật hàng loạt (batch-status) sang DANG_PHUC_VU -> không cho phép xóa bàn (409)
    batch = client.post(
        "/api/v1/tables/batch-status",
        headers=pv_headers,
        json={"ban_ids": [table_id], "trang_thai": "DANG_PHUC_VU"},
    )
    assert batch.status_code == 200
    assert batch.json()[0]["trang_thai"] == "DANG_PHUC_VU"
    assert client.delete(f"/api/v1/tables/{table_id}", headers=ql_headers).status_code == 409

    # Trả bàn về TRONG -> xóa bàn & khu vực rỗng thành công (204)
    assert (
        client.patch(f"/api/v1/tables/{table_id}/status", headers=pv_headers, json={"trang_thai": "TRONG"}).status_code
        == 200
    )
    assert client.delete(f"/api/v1/tables/{table_id}", headers=ql_headers).status_code == 204
    assert client.delete(f"/api/v1/areas/{area_id}", headers=ql_headers).status_code == 204


def test_uc03_reservations_conflict_checkin_and_expire_15m(m1_client) -> None:
    client, _ = m1_client
    pv_headers = _login_headers(client, "phucvu01")

    tables = client.get("/api/v1/tables", headers=pv_headers).json()
    free_table = next(t for t in tables if t["trang_thai"] == "TRONG" and t["suc_chua"] >= 6)
    arrival = (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat()

    # Vượt sức chứa -> 400
    too_many = client.post(
        "/api/v1/reservations",
        headers=pv_headers,
        json={
            "ma_ban": free_table["ma_ban"],
            "ten_kh": "Anh Tuấn",
            "so_dien_thoai": "0933445566",
            "thoi_gian_den": arrival,
            "so_khach": free_table["suc_chua"] + 2,
        },
    )
    assert too_many.status_code == 400

    # Đặt bàn hợp lệ -> tạo phiếu 201 & bàn chuyển sang DA_DAT
    created = client.post(
        "/api/v1/reservations",
        headers=pv_headers,
        json={
            "ma_ban": free_table["ma_ban"],
            "ten_kh": "Anh Tuấn",
            "so_dien_thoai": "0933445566",
            "thoi_gian_den": arrival,
            "so_khach": 4,
            "ghi_chu": "Ngồi gần quạt",
        },
    )
    assert created.status_code == 201
    res_id = created.json()["ma_dat_ban"]

    updated_table = next(
        t for t in client.get("/api/v1/tables", headers=pv_headers).json() if t["ma_ban"] == free_table["ma_ban"]
    )
    assert updated_table["trang_thai"] == "DA_DAT"

    # Đặt trùng cùng bàn & cùng khung giờ (±2h) -> 409 Conflict
    conflict = client.post(
        "/api/v1/reservations",
        headers=pv_headers,
        json={
            "ma_ban": free_table["ma_ban"],
            "ten_kh": "Chị Hoa",
            "so_dien_thoai": "0944556677",
            "thoi_gian_den": arrival,
            "so_khach": 4,
        },
    )
    assert conflict.status_code == 409

    # Xác nhận khách đến (check-in) -> phiếu DA_NHAN_BAN & bàn chuyển DANG_PHUC_VU
    checked_in = client.patch(f"/api/v1/reservations/{res_id}/check-in", headers=pv_headers)
    assert checked_in.status_code == 200
    assert checked_in.json()["trang_thai"] == "DA_NHAN_BAN"
    after_checkin = next(
        t for t in client.get("/api/v1/tables", headers=pv_headers).json() if t["ma_ban"] == free_table["ma_ban"]
    )
    assert after_checkin["trang_thai"] == "DANG_PHUC_VU"

    # Quét đơn đặt quá giờ 15 phút (dữ liệu seed có 1 đơn quá 20 phút ở bàn SV03) -> chuyển QUA_GIO & trả SV03 về TRONG
    expired = client.post("/api/v1/reservations/expire-overdue", headers=pv_headers)
    assert expired.status_code == 200
    assert expired.json()["so_don_qua_gio"] == 1
    sv03 = next(t for t in client.get("/api/v1/tables", headers=pv_headers).json() if t["so_ban"] == "SV03")
    assert sv03["trang_thai"] == "TRONG"
