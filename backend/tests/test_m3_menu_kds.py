"""Kiểm thử tự động toàn bộ Module 3 (Gói C):
- 3.1 Danh mục & Thực đơn CRUD, chặn don_gia <= 0, chặn xóa danh mục còn món
- 3.2 Quản lý tình trạng món (QT2) & tồn kho tùy chọn so_luong_con_lai
- 3.3 & 3.4 FSM theo trạm (QUAY_BIA 1 chạm vs BEP_NONG 2 bước), chặn chuyển ngược
- QT2 Edge Case: HET_MON khóa món toàn cục nhưng không hủy phiếu CHO_CHE_BIEN cũ
- Hợp đồng IMenuKdsService (snapshot, idempotent dispatch, tích hợp live M2 -> M3) & RBAC
"""

import asyncio
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import app
from app.modules.m1_tables_auth.repository import LocalSQLiteM1Repository
from app.modules.m1_tables_auth.router import get_m1_service
from app.modules.m1_tables_auth.service import M1TableAuthService
from app.modules.m2_orders_service.repository import LocalSQLiteM2Repository
from app.modules.m2_orders_service.router import get_m2_service
from app.modules.m2_orders_service.service import M2OrderService
from app.modules.m3_menu_kds.repository import LocalSQLiteM3Repository
from app.modules.m3_menu_kds.router import get_m3_service
from app.modules.m3_menu_kds.service import M3MenuKdsService
from app.proxies.supabase_auth_proxy import SupabaseAuthProxy


@pytest.fixture()
def m3_env(tmp_path: Path):
    db_file = str(tmp_path / "m3_test.db")
    settings = Settings(auth_mode="local", local_db_path=db_file)
    m1_repo = LocalSQLiteM1Repository(db_file)
    proxy = SupabaseAuthProxy(
        settings=settings,
        local_hash_getter=m1_repo.get_local_password_hash,
        local_hash_setter=m1_repo.save_local_auth_user,
    )
    m1_service = M1TableAuthService(repo=m1_repo, auth_proxy=proxy, settings=settings)
    m3_repo = LocalSQLiteM3Repository(db_file)
    m3_service = M3MenuKdsService(repo=m3_repo)
    m2_repo = LocalSQLiteM2Repository(db_file)
    m2_service = M2OrderService(
        repo=m2_repo,
        table_auth_service=m1_service,
        menu_kds_service=m3_service,
    )

    app.dependency_overrides[get_m1_service] = lambda: m1_service
    app.dependency_overrides[get_m2_service] = lambda: m2_service
    app.dependency_overrides[get_m3_service] = lambda: m3_service
    with TestClient(app) as client:
        yield client, m1_service, m2_service, m3_service
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, username: str, password: str = "123456") -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"ten_dang_nhap": username, "mat_khau": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_m3_health_and_category_menu_crud_and_validation(m3_env) -> None:
    client, _, _, _ = m3_env
    assert client.get("/api/v1/menu/health").json() == {"module": "m3_menu", "status": "ready"}
    assert client.get("/api/v1/kds/health").json() == {"module": "m3_kds", "status": "ready"}

    mgr = _login_headers(client, "quanly01")

    # Seed mặc định có 4 danh mục & 15 món
    cats = client.get("/api/v1/menu/categories", headers=mgr)
    assert cats.status_code == 200
    assert len(cats.json()) == 4

    items = client.get("/api/v1/menu/items", headers=mgr)
    assert items.status_code == 200
    assert len(items.json()) == 15

    # Tạo danh mục mới
    cat_res = client.post(
        "/api/v1/menu/categories",
        headers=mgr,
        json={"ten_danh_muc": "Lẩu đặc biệt", "tram_che_bien": "BEP_NONG", "thu_tu": 5},
    )
    assert cat_res.status_code == 201, cat_res.text
    cat_id = cat_res.json()["ma_danh_muc"]

    # Chặn don_gia = 0, don_gia < 0, ten_mon toàn khoảng trắng
    for bad_payload in [
        {
            "ma_mon_code": "M-FREE",
            "ten_mon": "Đá miễn phí",
            "ma_danh_muc": cat_id,
            "don_vi_tinh": "Cốc",
            "don_gia": 0,
        },
        {
            "ma_mon_code": "M-NEG",
            "ten_mon": "Lẩu lỗi giá",
            "ma_danh_muc": cat_id,
            "don_vi_tinh": "Nồi",
            "don_gia": -50000,
        },
        {
            "ma_mon_code": "M-BLK",
            "ten_mon": "   ",
            "ma_danh_muc": cat_id,
            "don_vi_tinh": "Nồi",
            "don_gia": 200000,
        },
    ]:
        bad_res = client.post("/api/v1/menu/items", headers=mgr, json=bad_payload)
        assert bad_res.status_code == 422

    # Tạo món hợp lệ
    item_res = client.post(
        "/api/v1/menu/items",
        headers=mgr,
        json={
            "ma_mon_code": "M-LAU01",
            "ten_mon": "Lẩu ếch măng cay",
            "ma_danh_muc": cat_id,
            "don_vi_tinh": "Nồi",
            "don_gia": 320000,
            "so_luong_con_lai": 5,
        },
    )
    assert item_res.status_code == 201, item_res.text
    item_id = item_res.json()["ma_mon"]
    assert item_res.json()["tram_che_bien"] == "BEP_NONG"

    # Chặn trùng ma_mon_code
    dup_res = client.post(
        "/api/v1/menu/items",
        headers=mgr,
        json={
            "ma_mon_code": "M-LAU01",
            "ten_mon": "Lẩu trùng mã",
            "ma_danh_muc": cat_id,
            "don_vi_tinh": "Nồi",
            "don_gia": 300000,
        },
    )
    assert dup_res.status_code == 409

    # Chặn xóa danh mục đang còn món (ON DELETE RESTRICT)
    del_cat_fail = client.delete(f"/api/v1/menu/categories/{cat_id}", headers=mgr)
    assert del_cat_fail.status_code == 409

    # Sửa giá & xóa món rồi xóa danh mục rỗng thành công
    patch_res = client.patch(
        f"/api/v1/menu/items/{item_id}",
        headers=mgr,
        json={"don_gia": 350000, "so_luong_con_lai": None},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["don_gia"] == 350000
    assert patch_res.json()["so_luong_con_lai"] is None

    assert client.delete(f"/api/v1/menu/items/{item_id}", headers=mgr).status_code == 204
    assert client.delete(f"/api/v1/menu/categories/{cat_id}", headers=mgr).status_code == 204


def test_m3_rbac_boundaries(m3_env) -> None:
    client, _, _, _ = m3_env
    assert client.get("/api/v1/menu/items").status_code == 401
    assert client.get("/api/v1/kds/tickets").status_code == 401

    waiter = _login_headers(client, "phucvu01")
    kitchen = _login_headers(client, "bep01")

    items = client.get("/api/v1/menu/items", headers=waiter).json()
    first_item = items[0]

    # Phục vụ không được sửa giá hay bật/tắt hết món
    assert (
        client.patch(
            f"/api/v1/menu/items/{first_item['ma_mon']}",
            headers=waiter,
            json={"don_gia": 99000},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/menu/items/{first_item['ma_mon']}/availability",
            headers=waiter,
            json={"con_mon": False},
        ).status_code
        == 403
    )

    # Bếp/Quầy bia không được sửa giá món (403), nhưng được đổi trạng thái còn/hết (200)
    assert (
        client.patch(
            f"/api/v1/menu/items/{first_item['ma_mon']}",
            headers=kitchen,
            json={"don_gia": 1000},
        ).status_code
        == 403
    )
    avail_res = client.patch(
        f"/api/v1/menu/items/{first_item['ma_mon']}/availability",
        headers=kitchen,
        json={"con_mon": False},
    )
    assert avail_res.status_code == 200
    assert avail_res.json()["con_mon"] is False


def test_m3_imenu_kds_contract_split_idempotent_and_stock_tracking(m3_env) -> None:
    client, _, _, m3_service = m3_env
    mgr = _login_headers(client, "quanly01")
    kitchen = _login_headers(client, "bep01")

    items = client.get("/api/v1/menu/items", headers=mgr).json()
    bia = next(i for i in items if i["ma_mon_code"] == "M-BIA01")  # QUAY_BIA, stock=None
    vit = next(i for i in items if i["ma_mon_code"] == "M-BC02")  # BEP_NONG, stock=8

    # Giảm tồn vịt xuống còn 3 để test biên tự khóa
    client.patch(
        f"/api/v1/menu/items/{vit['ma_mon']}/availability",
        headers=mgr,
        json={"so_luong_con_lai": 3},
    )

    snap = asyncio.run(m3_service.get_menu_item_snapshot(UUID(bia["ma_mon"])))
    assert snap["ma_mon_code"] == "M-BIA01"
    assert snap["tram_che_bien"] == "QUAY_BIA"
    assert snap["don_gia"] == 12000

    don_id = uuid4()
    ct_bia = uuid4()
    ct_vit = uuid4()

    # Gọi vượt tồn (4 > 3) phải bị chặn 409
    with pytest.raises(HTTPException) as exc_over:
        asyncio.run(
            m3_service.dispatch_order_items(
                don_id,
                [
                    {
                        "ma_chi_tiet": ct_vit,
                        "ma_mon": UUID(vit["ma_mon"]),
                        "so_ban": "SV-01",
                        "dot_goi": 1,
                        "so_luong": 4,
                    }
                ],
            )
        )
    assert exc_over.value.status_code == 409

    # Dispatch 2 cốc bia + 3 con vịt (về 0 -> tự khóa con_mon=False)
    payload = [
        {
            "ma_chi_tiet": ct_bia,
            "ma_mon": UUID(bia["ma_mon"]),
            "so_ban": "SV-01",
            "dot_goi": 1,
            "so_luong": 2,
            "ghi_chu": "Ít bọt",
        },
        {
            "ma_chi_tiet": ct_vit,
            "ma_mon": UUID(vit["ma_mon"]),
            "so_ban": "SV-01",
            "dot_goi": 1,
            "so_luong": 3,
            "ghi_chu": "Chặt sẵn",
        },
    ]
    created_1 = asyncio.run(m3_service.dispatch_order_items(don_id, payload))
    assert len(created_1) == 2

    # Gọi lại cùng ma_chi_tiet phải idempotent (không sinh thêm phiếu)
    created_2 = asyncio.run(m3_service.dispatch_order_items(don_id, payload))
    assert [t.ma_phieu for t in created_2] == [t.ma_phieu for t in created_1]
    quay_bia_don = [
        t
        for t in client.get("/api/v1/kds/tickets?station=QUAY_BIA", headers=kitchen).json()
        if t["ma_don"] == str(don_id)
    ]
    bep_nong_don = [
        t
        for t in client.get("/api/v1/kds/tickets?station=BEP_NONG", headers=kitchen).json()
        if t["ma_don"] == str(don_id)
    ]
    assert len(quay_bia_don) == 1
    assert len(bep_nong_don) == 1

    # Vịt đã về 0 -> con_mon=False -> get_menu_item_snapshot chặn theo QT2
    with pytest.raises(HTTPException) as exc_qt2:
        asyncio.run(m3_service.get_menu_item_snapshot(UUID(vit["ma_mon"])))
    assert exc_qt2.value.status_code == 409

    # Không cho bật con_mon=True khi so_luong_con_lai vẫn = 0
    bad_reopen = client.patch(
        f"/api/v1/menu/items/{vit['ma_mon']}/availability",
        headers=kitchen,
        json={"con_mon": True},
    )
    assert bad_reopen.status_code == 409

    # Nhập thêm 4 con -> tự mở lại con_mon=True
    good_reopen = client.patch(
        f"/api/v1/menu/items/{vit['ma_mon']}/availability",
        headers=kitchen,
        json={"so_luong_con_lai": 4},
    )
    assert good_reopen.status_code == 200
    assert good_reopen.json()["con_mon"] is True


def test_m3_station_fsm_and_qt2_out_of_stock_edge_case(m3_env) -> None:
    client, _, _, _ = m3_env
    waiter = _login_headers(client, "phucvu01")
    kitchen = _login_headers(client, "bep01")
    mgr = _login_headers(client, "quanly01")

    items = client.get("/api/v1/menu/items", headers=waiter).json()
    bia = next(i for i in items if i["ma_mon_code"] == "M-BIA01")
    bo_xao = next(i for i in items if i["ma_mon_code"] == "M-BC01")

    # Đẩy 1 phiếu Quầy bia + 2 phiếu Bò xào (Bàn SV-01 & TN-01) + 1 phiếu Phục vụ hủy
    ct_huy = str(uuid4())
    dispatch = client.post(
        "/api/v1/kds/dispatch",
        headers=waiter,
        json={
            "ma_don": str(uuid4()),
            "items": [
                {
                    "ma_chi_tiet": str(uuid4()),
                    "ma_mon": bia["ma_mon"],
                    "so_ban": "SV-01",
                    "dot_goi": 1,
                    "so_luong": 4,
                },
                {
                    "ma_chi_tiet": str(uuid4()),
                    "ma_mon": bo_xao["ma_mon"],
                    "so_ban": "SV-01",
                    "dot_goi": 1,
                    "so_luong": 1,
                },
                {
                    "ma_chi_tiet": str(uuid4()),
                    "ma_mon": bo_xao["ma_mon"],
                    "so_ban": "TN-01",
                    "dot_goi": 1,
                    "so_luong": 1,
                },
                {
                    "ma_chi_tiet": ct_huy,
                    "ma_mon": bia["ma_mon"],
                    "so_ban": "TN-02",
                    "dot_goi": 1,
                    "so_luong": 1,
                },
            ],
        },
    )
    assert dispatch.status_code == 201, dispatch.text
    tickets = dispatch.json()
    t_bia, t_bo_1, t_bo_2, t_huy = tickets

    # 1) Quầy bia hỗ trợ 1 chạm CHO_CHE_BIEN -> DA_RA_MON
    res_bia_done = client.patch(
        f"/api/v1/kds/tickets/{t_bia['ma_phieu']}/status",
        headers=kitchen,
        json={"trang_thai": "DA_RA_MON"},
    )
    assert res_bia_done.status_code == 200
    assert res_bia_done.json()["trang_thai"] == "DA_RA_MON"

    # Chặn chuyển ngược từ DA_RA_MON -> DANG_LAM
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{t_bia['ma_phieu']}/status",
            headers=kitchen,
            json={"trang_thai": "DANG_LAM"},
        ).status_code
        == 409
    )

    # 2) Bếp nóng chặn nhảy cóc CHO_CHE_BIEN -> DA_RA_MON
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{t_bo_1['ma_phieu']}/status",
            headers=kitchen,
            json={"trang_thai": "DA_RA_MON"},
        ).status_code
        == 409
    )

    # Phục vụ chỉ được hủy phiếu CHO_CHE_BIEN -> DA_HUY, không được bấm DA_RA_MON
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{t_huy['ma_phieu']}/status",
            headers=waiter,
            json={"trang_thai": "DA_RA_MON"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{t_huy['ma_phieu']}/status",
            headers=waiter,
            json={"trang_thai": "DA_HUY"},
        ).status_code
        == 200
    )

    # 3) QT2 Edge Case: Bếp báo phiếu Bò xào 1 là HET_MON
    het_res = client.patch(
        f"/api/v1/kds/tickets/{t_bo_1['ma_phieu']}/status",
        headers=kitchen,
        json={"trang_thai": "HET_MON"},
    )
    assert het_res.status_code == 200
    assert het_res.json()["trang_thai"] == "HET_MON"

    # Món Bò xào bị khóa trên thực đơn
    bo_after = next(
        i for i in client.get("/api/v1/menu/items", headers=waiter).json() if i["ma_mon"] == bo_xao["ma_mon"]
    )
    assert bo_after["con_mon"] is False

    # Phiếu Bò xào 2 vẫn giữ CHO_CHE_BIEN nhưng mang cờ cảnh báo mon_da_het = True
    pending_bep = client.get("/api/v1/kds/tickets?station=BEP_NONG", headers=kitchen).json()
    pending_ids = {t["ma_phieu"] for t in pending_bep}
    assert t_bo_1["ma_phieu"] not in pending_ids
    bo_2_pending = next(t for t in pending_bep if t["ma_phieu"] == t_bo_2["ma_phieu"])
    assert bo_2_pending["trang_thai"] == "CHO_CHE_BIEN"
    assert bo_2_pending["mon_da_het"] is True

    # Mở bán lại Bò xào không được hồi sinh phiếu 1 đã HET_MON
    client.patch(
        f"/api/v1/menu/items/{bo_xao['ma_mon']}/availability",
        headers=mgr,
        json={"con_mon": True},
    )
    all_bep = client.get(
        "/api/v1/kds/tickets?station=BEP_NONG&include_completed=true", headers=kitchen
    ).json()
    t1_after = next(t for t in all_bep if t["ma_phieu"] == t_bo_1["ma_phieu"])
    assert t1_after["trang_thai"] == "HET_MON"


def test_m2_to_m3_cross_module_integration_and_sync(m3_env) -> None:
    client, _, _, _ = m3_env
    waiter = _login_headers(client, "phucvu01")
    kitchen = _login_headers(client, "bep01")

    # Lấy bàn trống thực tế từ M1 và mở bàn qua M2
    tables = client.get("/api/v1/tables", headers=waiter).json()
    empty_table = next(t for t in tables if t["trang_thai"] == "TRONG")
    open_res = client.post(
        "/api/v1/orders/open",
        headers=waiter,
        json={"ma_ban_ids": [empty_table["ma_ban"]], "so_khach": 4},
    )
    assert open_res.status_code == 201, open_res.text
    don_id = open_res.json()["ma_don"]

    items = client.get("/api/v1/menu/items", headers=waiter).json()
    bia = next(i for i in items if i["ma_mon_code"] == "M-BIA01")
    nem = next(i for i in items if i["ma_mon_code"] == "M-NN02")

    # Phục vụ gọi Đợt 1 qua M2 -> tự đẩy sang M3 KDS thông qua IMenuKdsService
    round_res = client.post(
        f"/api/v1/orders/{don_id}/rounds",
        headers=waiter,
        json={
            "items": [
                {"ma_mon": bia["ma_mon"], "so_luong": 3, "ghi_chu": "Ít bọt"},
                {"ma_mon": nem["ma_mon"], "so_luong": 1, "ghi_chu": "Rán giòn"},
            ]
        },
    )
    assert round_res.status_code == 201, round_res.text

    # KDS nhận được đúng phiếu tách 2 trạm
    kds_bia = [
        t
        for t in client.get("/api/v1/kds/tickets?station=QUAY_BIA", headers=kitchen).json()
        if t["ma_don"] == don_id
    ]
    kds_bep = [
        t
        for t in client.get("/api/v1/kds/tickets?station=BEP_NONG", headers=kitchen).json()
        if t["ma_don"] == don_id
    ]
    assert len(kds_bia) == 1 and kds_bia[0]["so_luong"] == 3
    assert len(kds_bep) == 1 and kds_bep[0]["ghi_chu"] == "Rán giòn"

    # Quầy bia ra món 1 chạm; Bếp nóng nhận nấu -> ra món
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{kds_bia[0]['ma_phieu']}/status",
            headers=kitchen,
            json={"trang_thai": "DA_RA_MON"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{kds_bep[0]['ma_phieu']}/status",
            headers=kitchen,
            json={"trang_thai": "DANG_LAM"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/kds/tickets/{kds_bep[0]['ma_phieu']}/status",
            headers=kitchen,
            json={"trang_thai": "DA_RA_MON"},
        ).status_code
        == 200
    )

    # Kiểm tra chi tiết đơn M2 đã đồng bộ trạng thái DA_RA_MON từ M3
    order_detail = client.get(f"/api/v1/orders/{don_id}", headers=waiter).json()
    round_items = order_detail["cac_dot_goi"][0]["items"]
    assert all(it["trang_thai"] == "DA_RA_MON" for it in round_items)
