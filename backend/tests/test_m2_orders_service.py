"""Kiểm thử tự động toàn bộ Module 2 (Gói B):
- 2.1 Mở bàn & QT1
- 2.2 Gọi món nhiều đợt, tách 2 trạm QUAY_BIA / BEP_NONG, QT2 (hết món/tồn), QT3 (cố định đơn giá)
- 2.3 Sửa món chưa làm & Hủy món có kiểm soát (Inline Manager Override)
- 2.4 Chuyển bàn, Gộp bàn trống, Gộp 2 đơn mở, Tách bàn & Tách đơn tại chỗ tuân thủ QT1
- Hợp đồng đóng băng IOrderService (get_open_order_summary, close_order_as_paid) & RBAC
- Kiểm tra tĩnh 002_m2_orders_service.sql
"""

from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.modules.m1_tables_auth.repository import LocalSQLiteM1Repository
from app.modules.m1_tables_auth.router import get_m1_service
from app.modules.m1_tables_auth.service import M1TableAuthService
from app.modules.m2_orders_service.repository import LocalSQLiteM2Repository
from app.modules.m2_orders_service.router import get_m2_service
from app.modules.m2_orders_service.service import M2OrderService
from app.proxies.supabase_auth_proxy import SupabaseAuthProxy

ROOT_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture()
def m2_env(tmp_path: Path):
    db_file = str(tmp_path / "m2_test.db")
    settings = Settings(auth_mode="local", local_db_path=db_file)
    m1_repo = LocalSQLiteM1Repository(db_file)
    proxy = SupabaseAuthProxy(
        settings=settings,
        local_hash_getter=m1_repo.get_local_password_hash,
        local_hash_setter=m1_repo.save_local_auth_user,
    )
    m1_service = M1TableAuthService(repo=m1_repo, auth_proxy=proxy, settings=settings)

    m2_repo = LocalSQLiteM2Repository(db_file)
    m2_service = M2OrderService(repo=m2_repo, table_auth_service=m1_service)

    app.dependency_overrides[get_m1_service] = lambda: m1_service
    app.dependency_overrides[get_m2_service] = lambda: m2_service
    with TestClient(app) as client:
        yield client, m1_service, m2_service, m2_repo
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, username: str, password: str = "123456") -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"ten_dang_nhap": username, "mat_khau": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_sql_migration_002_objects_and_constraints() -> None:
    sql_path = ROOT_DIR / "supabase" / "migrations" / "002_m2_orders_service.sql"
    assert sql_path.exists()
    sql_text = sql_path.read_text(encoding="utf-8")

    for required in [
        "public.don_phuc_vu",
        "public.don_phuc_vu_ban",
        "public.chi_tiet_order",
        "public.lich_su_ban",
        "uq_m2_qt1_ban_dang_mo",
        "don_gia_tai_thoi_diem_goi",
        "trg_m2_guard_cancel_approval",
        "trg_m2_release_tables_on_order_close",
        "fn_m3_attach_m2_fks",
        "ENABLE ROW LEVEL SECURITY",
    ]:
        assert required in sql_text, f"Thiếu đối tượng SQL bắt buộc: {required}"


def test_m2_open_table_qt1_and_multi_round_qt2_qt3(m2_env) -> None:
    client, _, _, m2_repo = m2_env
    pv = _login_headers(client, "phucvu01")
    bep = _login_headers(client, "bep01")

    # Kiểm tra RBAC: BEP_QUAY_BIA không được mở bàn (403)
    tables = client.get("/api/v1/tables", headers=pv).json()
    sv02 = next(t for t in tables if t["so_ban"] == "SV02")
    assert (
        client.post(
            "/api/v1/orders/open",
            headers=bep,
            json={"ma_ban_ids": [sv02["ma_ban"]], "so_khach": 4},
        ).status_code
        == 403
    )

    # 2.1 Mở bàn SV02 thành công -> bàn chuyển DANG_PHUC_VU
    opened = client.post(
        "/api/v1/orders/open",
        headers=pv,
        json={"ma_ban_ids": [sv02["ma_ban"]], "so_khach": 4, "ghi_chu": "Nhóm bạn cũ"},
    )
    assert opened.status_code == 201, opened.text
    order = opened.json()
    don_id = order["ma_don"]
    assert order["trang_thai"] == "DANG_MO"
    assert order["dot_hien_tai"] == 0
    assert order["danh_sach_ban"][0]["so_ban"] == "SV02"

    # Kiểm tra QT1: mở lại bàn SV02 đang có đơn mở phải bị chặn 409
    dup_open = client.post(
        "/api/v1/orders/open",
        headers=pv,
        json={"ma_ban_ids": [sv02["ma_ban"]], "so_khach": 2},
    )
    assert dup_open.status_code == 409

    # Lấy thực đơn để gọi Đợt 1 gồm 1 món QUAY_BIA (Bia hơi cốc) + 1 món BEP_NONG (Bò xào)
    menu = client.get("/api/v1/orders/menu-catalog", headers=pv).json()
    bia_coc = next(m for m in menu if m["ma_mon_code"] == "M-BIA01")
    bo_xao = next(m for m in menu if m["ma_mon_code"] == "M-BC01")
    vit_nuong = next(m for m in menu if m["ma_mon_code"] == "M-BC02")

    # 2.2 Gọi Đợt 1
    r1 = client.post(
        f"/api/v1/orders/{don_id}/rounds",
        headers=pv,
        json={
            "items": [
                {"ma_mon": bia_coc["ma_mon"], "so_luong": 4, "ghi_chu": "Ít bọt"},
                {"ma_mon": bo_xao["ma_mon"], "so_luong": 1, "ghi_chu": "Ít cay, không hành"},
            ]
        },
    )
    assert r1.status_code == 201, r1.text
    o1 = r1.json()
    assert o1["dot_hien_tai"] == 1
    assert o1["so_mon_quay_bia"] == 4
    assert o1["so_mon_bep_nong"] == 1
    assert o1["tong_tien_tam_tinh"] == 4 * 12000 + 145000

    # Kiểm tra KDS tickets được tách đúng 2 trạm QUAY_BIA & BEP_NONG
    tickets = m2_repo.list_kds_tickets_for_order(don_id)
    assert len(tickets) == 2
    assert {t["tram_che_bien"] for t in tickets} == {"QUAY_BIA", "BEP_NONG"}

    # Kiểm tra QT3: tăng giá bia hơi từ 12,000 -> 18,000 sau Đợt 1; gọi Đợt 2 phải giữ nguyên giá Đợt 1!
    m2_repo.set_menu_item_price_or_availability(bia_coc["ma_mon"], don_gia=18000)
    r2 = client.post(
        f"/api/v1/orders/{don_id}/rounds",
        headers=pv,
        json={"items": [{"ma_mon": bia_coc["ma_mon"], "so_luong": 2}]},
    )
    assert r2.status_code == 201, r2.text
    o2 = r2.json()
    assert o2["dot_hien_tai"] == 2
    dot1_bia = next(it for it in o2["cac_dot_goi"][0]["items"] if it["ma_mon"] == bia_coc["ma_mon"])
    dot2_bia = next(it for it in o2["cac_dot_goi"][1]["items"] if it["ma_mon"] == bia_coc["ma_mon"])
    assert dot1_bia["don_gia_tai_thoi_diem_goi"] == 12000
    assert dot2_bia["don_gia_tai_thoi_diem_goi"] == 18000
    assert o2["tong_tien_tam_tinh"] == 4 * 12000 + 145000 + 2 * 18000

    # Kiểm tra QT2: đánh dấu Vịt nướng hết món -> gọi thêm bị chặn 409
    m2_repo.set_menu_item_price_or_availability(vit_nuong["ma_mon"], con_mon=False)
    blocked = client.post(
        f"/api/v1/orders/{don_id}/rounds",
        headers=pv,
        json={"items": [{"ma_mon": vit_nuong["ma_mon"], "so_luong": 1}]},
    )
    assert blocked.status_code == 409


def test_m2_modify_and_controlled_cancel_manager_override(m2_env) -> None:
    client, _, _, _ = m2_env
    pv = _login_headers(client, "phucvu01")
    bep = _login_headers(client, "bep01")

    # Dùng đơn demo SV01 đã có đủ trạng thái: CHO_CHE_BIEN, DANG_LAM, DA_RA_MON
    orders = client.get("/api/v1/orders", headers=pv).json()
    demo_sv01 = next(o for o in orders if o["ma_don_code"] == "DPV-DEMO-001")
    don_id = demo_sv01["ma_don"]
    all_items = [it for r in demo_sv01["cac_dot_goi"] for it in r["items"]]

    item_cho = next(it for it in all_items if it["trang_thai"] == "CHO_CHE_BIEN")
    item_dang_lam = next(it for it in all_items if it["trang_thai"] == "DANG_LAM")
    item_da_ra = next(it for it in all_items if it["trang_thai"] == "DA_RA_MON")

    # 2.3a Sửa số lượng món CHO_CHE_BIEN -> thành công 200
    patched = client.patch(
        f"/api/v1/orders/{don_id}/items/{item_cho['ma_chi_tiet']}",
        headers=pv,
        json={"so_luong": 3, "ghi_chu": "Đổi thành 3 phần"},
    )
    assert patched.status_code == 200, patched.text

    # Sửa món DANG_LAM -> bị chặn 409
    assert (
        client.patch(
            f"/api/v1/orders/{don_id}/items/{item_dang_lam['ma_chi_tiet']}",
            headers=pv,
            json={"so_luong": 5},
        ).status_code
        == 409
    )

    # 2.3b Phục vụ tự hủy món CHO_CHE_BIEN (không cần Quản lý) -> thành công 200
    c_cho = client.post(
        f"/api/v1/orders/{don_id}/items/{item_cho['ma_chi_tiet']}/cancel",
        headers=pv,
        json={"ly_do_huy": "Khách đổi sang gọi bia cốc"},
    )
    assert c_cho.status_code == 200, c_cho.text
    cancelled_cho = next(
        it for r in c_cho.json()["cac_dot_goi"] for it in r["items"] if it["ma_chi_tiet"] == item_cho["ma_chi_tiet"]
    )
    assert cancelled_cho["trang_thai"] == "DA_HUY"
    assert cancelled_cho["nguoi_duyet_huy"] is None

    # Phục vụ hủy món DANG_LAM mà KHÔNG nhập tài khoản Quản lý -> bị chặn 403
    c_no_mgr = client.post(
        f"/api/v1/orders/{don_id}/items/{item_dang_lam['ma_chi_tiet']}/cancel",
        headers=pv,
        json={"ly_do_huy": "Khách chờ lâu"},
    )
    assert c_no_mgr.status_code == 403

    # Phục vụ nhập tài khoản không phải QUAN_LY (thungan01) -> bị chặn 403
    c_wrong_role = client.post(
        f"/api/v1/orders/{don_id}/items/{item_dang_lam['ma_chi_tiet']}/cancel",
        headers=pv,
        json={
            "ly_do_huy": "Khách chờ lâu",
            "quan_ly_ten_dang_nhap": "thungan01",
            "quan_ly_mat_khau": "123456",
        },
    )
    assert c_wrong_role.status_code == 403

    # Inline Manager Override đúng tài khoản QUAN_LY (quanly01 / 123456) -> thành công 200 & lưu vết
    c_ok = client.post(
        f"/api/v1/orders/{don_id}/items/{item_dang_lam['ma_chi_tiet']}/cancel",
        headers=pv,
        json={
            "ly_do_huy": "Khách dị ứng cần tây, Quản lý xác nhận",
            "quan_ly_ten_dang_nhap": "quanly01",
            "quan_ly_mat_khau": "123456",
        },
    )
    assert c_ok.status_code == 200, c_ok.text
    cancelled_dl = next(
        it for r in c_ok.json()["cac_dot_goi"] for it in r["items"] if it["ma_chi_tiet"] == item_dang_lam["ma_chi_tiet"]
    )
    assert cancelled_dl["trang_thai"] == "DA_HUY"
    assert cancelled_dl["nguoi_duyet_huy"] is not None
    assert cancelled_dl["ten_nguoi_duyet_huy"] == "Nguyễn Đình Huy"

    # Bếp đồng bộ trạng thái 1 món còn lại & Quản lý tự hủy món DA_RA_MON trực tiếp
    ql = _login_headers(client, "quanly01")
    assert (
        client.post(
            f"/api/v1/orders/{don_id}/items/{item_da_ra['ma_chi_tiet']}/cancel",
            headers=ql,
            json={"ly_do_huy": "Món nguội, bù đĩa mới cho khách"},
        ).status_code
        == 200
    )
    # Bếp gọi PATCH /status hợp lệ
    remaining_cho = next(
        it for r in c_ok.json()["cac_dot_goi"] for it in r["items"] if it["trang_thai"] == "CHO_CHE_BIEN"
    )
    st_res = client.patch(
        f"/api/v1/orders/{don_id}/items/{remaining_cho['ma_chi_tiet']}/status",
        headers=bep,
        json={"trang_thai": "DANG_LAM"},
    )
    assert st_res.status_code == 200


def test_m2_transfer_merge_split_and_iorder_contract(m2_env) -> None:
    client, _, m2_service, _ = m2_env
    pv = _login_headers(client, "phucvu01")
    tn = _login_headers(client, "thungan01")

    tables = client.get("/api/v1/tables", headers=pv).json()
    sv02 = next(t for t in tables if t["so_ban"] == "SV02")
    sv05 = next(t for t in tables if t["so_ban"] == "SV05")
    tn01 = next(t for t in tables if t["so_ban"] == "TN01")
    tn03 = next(t for t in tables if t["so_ban"] == "TN03")

    orders = client.get("/api/v1/orders", headers=pv).json()
    don_sv01 = next(o for o in orders if o["ma_don_code"] == "DPV-DEMO-001")
    don_tn02 = next(o for o in orders if o["ma_don_code"] == "DPV-DEMO-002")

    # 2.4a Chuyển bàn SV01 -> SV02 (trời mưa/đổi chỗ)
    sv01_ban_id = don_sv01["danh_sach_ban"][0]["ma_ban"]
    tr = client.post(
        f"/api/v1/orders/{don_sv01['ma_don']}/transfer",
        headers=pv,
        json={"ma_ban_nguon": sv01_ban_id, "ma_ban_dich": sv02["ma_ban"], "ghi_chu": "Chuyển chỗ mát"},
    )
    assert tr.status_code == 200, tr.text
    assert [b["so_ban"] for b in tr.json()["danh_sach_ban"]] == ["SV02"]
    tables_after_tr = {t["so_ban"]: t["trang_thai"] for t in client.get("/api/v1/tables", headers=pv).json()}
    assert tables_after_tr["SV01"] == "TRONG"
    assert tables_after_tr["SV02"] == "DANG_PHUC_VU"

    # 2.4b Gộp bàn (1) ghép thêm bàn trống SV05 và (2) gộp luôn đơn TN02 đang mở vào đơn SV02
    mg = client.post(
        f"/api/v1/orders/{don_sv01['ma_don']}/merge",
        headers=pv,
        json={
            "ma_ban_them_ids": [sv05["ma_ban"]],
            "ma_don_bi_gop": don_tn02["ma_don"],
            "ghi_chu": "Nhập 2 nhóm bạn",
        },
    )
    assert mg.status_code == 200, mg.text
    merged = mg.json()
    assert sorted(b["so_ban"] for b in merged["danh_sach_ban"]) == ["SV02", "SV05", "TN02"]
    assert merged["so_khach"] == don_sv01["so_khach"] + don_tn02["so_khach"]
    # Đơn bị gộp đổi sang DA_HUY & gắn don_gop_vao_id
    closed_tn02 = client.get(f"/api/v1/orders/{don_tn02['ma_don']}", headers=pv).json()
    assert closed_tn02["trang_thai"] == "DA_HUY"
    assert closed_tn02["don_gop_vao_id"] == don_sv01["ma_don"]

    # 2.4c-1 Tách đơn thanh toán riêng tại chỗ (TACH_DON_TAI_CHO — tuân thủ QT1, không chiếm bàn vật lý)
    merged_items = [it for r in merged["cac_dot_goi"] for it in r["items"]]
    bia_item = next(it for it in merged_items if it["so_luong"] >= 2)
    split_inplace = client.post(
        f"/api/v1/orders/{don_sv01['ma_don']}/split",
        headers=pv,
        json={
            "kieu_tach": "TACH_DON_TAI_CHO",
            "so_khach_moi": 2,
            "items": [{"ma_chi_tiet": bia_item["ma_chi_tiet"], "so_luong_tach": 2}],
            "ghi_chu": "2 anh về sớm trả riêng",
        },
    )
    assert split_inplace.status_code == 200, split_inplace.text
    child_order = split_inplace.json()["don_moi"]
    assert child_order["trang_thai"] == "CHO_THANH_TOAN"
    assert child_order["don_goc_id"] == don_sv01["ma_don"]
    assert child_order["danh_sach_ban"] == []  # Không chiếm bàn vật lý -> QT1 giữ nguyên 100%!
    assert child_order["tong_so_mon_hop_le"] == 2

    # 2.4c-2 Tách bàn sang bàn trống TN01 (TACH_BAN)
    updated_parent = split_inplace.json()["don_nguon"]
    other_item = next(it for r in updated_parent["cac_dot_goi"] for it in r["items"] if it["ma_chi_tiet"] != bia_item["ma_chi_tiet"])
    split_table = client.post(
        f"/api/v1/orders/{don_sv01['ma_don']}/split",
        headers=pv,
        json={
            "kieu_tach": "TACH_BAN",
            "ma_ban_dich": tn01["ma_ban"],
            "so_khach_moi": 2,
            "items": [{"ma_chi_tiet": other_item["ma_chi_tiet"], "so_luong_tach": 1}],
        },
    )
    assert split_table.status_code == 200, split_table.text
    split_table_order = split_table.json()["don_moi"]
    assert split_table_order["trang_thai"] == "DANG_MO"
    assert [b["so_ban"] for b in split_table_order["danh_sach_ban"]] == ["TN01"]

    # Kiểm tra lịch sử biến động bàn ghi đủ sự kiện
    hist = client.get(f"/api/v1/orders/{don_sv01['ma_don']}/history", headers=pv).json()
    event_types = {h["loai_bien_dong"] for h in hist}
    assert {"MO_BAN", "CHUYEN_BAN", "GOP_BAN", "TACH_DON", "TACH_BAN"}.issubset(event_types)

    # Báo thanh toán + kiểm tra hợp đồng IOrderService (get_open_order_summary & close_order_as_paid)
    req_pay = client.post(f"/api/v1/orders/{don_sv01['ma_don']}/request-checkout", headers=pv)
    assert req_pay.status_code == 200, req_pay.text
    assert req_pay.json()["trang_thai"] == "CHO_THANH_TOAN"

    summary = client.get(f"/api/v1/orders/{don_sv01['ma_don']}/summary", headers=tn)
    assert summary.status_code == 200
    assert summary.json()["tong_tien_tam_tinh"] == req_pay.json()["tong_tien_tam_tinh"]

    # Thu ngân đóng đơn đã thanh toán -> toàn bộ bàn gắn với đơn tự trả về TRONG (thỏa PT-04)
    paid = client.post(f"/api/v1/orders/{don_sv01['ma_don']}/close-paid", headers=tn)
    assert paid.status_code == 200
    tables_after_pay = {t["so_ban"]: t["trang_thai"] for t in client.get("/api/v1/tables", headers=pv).json()}
    assert tables_after_pay["SV02"] == "TRONG"
    assert tables_after_pay["SV05"] == "TRONG"
    assert tables_after_pay["TN02"] == "TRONG"
    assert tables_after_pay["TN01"] == "DANG_PHUC_VU"  # Bàn tách ra vẫn đang mở độc lập
    assert tables_after_pay["TN03"] == "TRONG"

    # Mở lại SV02 sau khi đã thanh toán thành công -> chứng minh QT1 đã giải phóng bàn
    reopen = client.post(
        "/api/v1/orders/open",
        headers=pv,
        json={"ma_ban_ids": [sv02["ma_ban"]], "so_khach": 3},
    )
    assert reopen.status_code == 201
    # Kiểm tra phương thức async IOrderService trực tiếp
    assert UUID(summary.json()["ma_don"]) == UUID(don_sv01["ma_don"])
    assert hasattr(m2_service, "get_open_order_summary") and hasattr(m2_service, "close_order_as_paid")
