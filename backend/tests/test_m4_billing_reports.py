"""Kiểm thử nghiệp vụ, tính nguyên tử và REST/JWT thực cho riêng M4."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
from jose import jwt
from pydantic import ValidationError
import pytest

from app.core.config import Settings, get_settings
from app.core.security import CurrentUser, UserRole
from app.main import app
from app.modules.m4_billing_reports.calculations import calculate_quote
from app.modules.m4_billing_reports.mock_data import DEMO_CASHIER_ID, create_mock_repository
from app.modules.m4_billing_reports.models import ItemStatus, OrderStatus, PaymentMethod, VN_TZ
from app.modules.m4_billing_reports.repository import MockBillingRepository
from app.modules.m4_billing_reports.router import get_billing_service
from app.modules.m4_billing_reports.schemas import CloseShiftRequest, OpenShiftRequest, PaymentRequest, QuoteRequest
from app.modules.m4_billing_reports.service import BillingError, BillingService

NOW = datetime(2026, 12, 12, 16, 0, tzinfo=VN_TZ)


@pytest.fixture
def user():
    return CurrentUser(user_id=str(DEMO_CASHIER_ID), ma_nv=str(DEMO_CASHIER_ID), vai_tro=UserRole.THU_NGAN, email="cashier@demo.local")


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setattr("app.modules.m4_billing_reports.service.now_vn", lambda: NOW)
    return BillingService(create_mock_repository(NOW))


def request_for(service, order, method=PaymentMethod.TIEN_MAT, **overrides):
    pricing = {k: overrides.pop(k) for k in ("loai_giam_gia", "gia_tri_giam", "vat_phan_tram") if k in overrides}
    quote = service.quote(order.ma_don, QuoteRequest(**pricing))
    return PaymentRequest(**pricing, **{
        "phuong_thuc": method, "tien_khach_dua": 1000000 if method == PaymentMethod.TIEN_MAT else None,
        "da_nhan_tien_qr": method == PaymentMethod.CHUYEN_KHOAN_QR,
        "tong_du_kien": quote.tong_thanh_toan, "phien_ban": quote.phien_ban, **overrides,
    })


def test_seed_consistent_and_at_least_30_days(service):
    invoices, shifts = service.repository.invoices(), service.repository.shifts()
    assert len(invoices) == 92 and len(shifts) == 31
    assert len({i.thoi_gian.date() for i in invoices}) >= 30
    assert {i.phuong_thuc for i in invoices} == set(PaymentMethod)
    assert len(service.pending_orders()) == 3
    for invoice in invoices:
        assert service.repository.order(invoice.ma_don).trang_thai == OrderStatus.DA_THANH_TOAN
        assert invoice.don.ma_ca == invoice.ma_ca
        shift = service.repository.shift(invoice.ma_ca)
        assert shift.ma_nv == invoice.ma_nv
        assert shift.bat_dau <= invoice.thoi_gian
        assert shift.ket_thuc is None or invoice.thoi_gian <= shift.ket_thuc
        recalculated = calculate_quote(invoice.don, QuoteRequest(**invoice.tam_tinh.model_dump(include={"loai_giam_gia", "gia_tri_giam", "vat_phan_tram"})))
        assert recalculated == invoice.tam_tinh
    assert create_mock_repository(NOW).invoices() == invoices


def test_subtotal_excludes_cancelled(service):
    order = service.pending_orders()[0]
    quote = service.quote(order.ma_don, QuoteRequest())
    assert quote.tien_mon == 335000
    assert quote.tien_vat == 26800 and quote.tong_thanh_toan == 361800
    cancelled = order.cac_dot[1].items[2]
    assert cancelled.trang_thai == ItemStatus.DA_HUY and cancelled.thanh_tien == 0


@pytest.mark.parametrize("pricing,expected", [
    ({"loai_giam_gia": "PHAN_TRAM", "gia_tri_giam": 10}, (33500, 301500, 24120, 325620)),
    ({"gia_tri_giam": 15000}, (15000, 320000, 25600, 345600)),
    ({"loai_giam_gia": "PHAN_TRAM", "gia_tri_giam": 100}, (335000, 0, 0, 0)),
    ({"vat_phan_tram": 0}, (0, 335000, 0, 335000)),
])
def test_discount_and_vat(service, pricing, expected):
    quote = service.quote(service.pending_orders()[0].ma_don, QuoteRequest(**pricing))
    assert (quote.tien_giam, quote.sau_giam_gia, quote.tien_vat, quote.tong_thanh_toan) == expected


def test_round_half_up_and_unavailable_item(service):
    order = service.pending_orders()[0]
    item = order.cac_dot[0].items[0].model_copy(update={"so_luong": 1, "don_gia": 10005})
    missing = item.model_copy(update={"ma_chi_tiet": uuid4(), "trang_thai": ItemStatus.HET_MON})
    batch = order.cac_dot[0].model_copy(update={"items": [item, missing]})
    tiny = order.model_copy(update={"cac_dot": [batch]})
    quote = calculate_quote(tiny, QuoteRequest(loai_giam_gia="PHAN_TRAM", gia_tri_giam=10))
    assert quote.tien_mon == 10005 and quote.tien_giam == 1001
    assert quote.tien_vat == 720 and quote.tong_thanh_toan == 9724


@pytest.mark.parametrize("body", [
    {"gia_tri_giam": -1}, {"gia_tri_giam": 1.5},
    {"loai_giam_gia": "PHAN_TRAM", "gia_tri_giam": 101},
    {"vat_phan_tram": -1}, {"vat_phan_tram": 101},
    {"vat_phan_tram": float("nan")}, {"gia_tri_giam": float("inf")},
    {"loai_giam_gia": "KHAC"}, {"tong_thanh_toan": 1},
    {"vat_phan_tram": True}, {"gia_tri_giam": False},
    {"vat_phan_tram": 8.12345}, {"loai_giam_gia": "PHAN_TRAM", "gia_tri_giam": 5.12345},
])
def test_invalid_pricing_schema(body):
    with pytest.raises(ValidationError): QuoteRequest(**body)


def test_discount_cannot_exceed_subtotal(service):
    with pytest.raises(BillingError, match="vượt quá"):
        service.quote(service.pending_orders()[0].ma_don, QuoteRequest(gia_tri_giam=335001))


def test_cash_payment_updates_order_table_shift_report(service, user):
    order = service.pending_orders()[0]
    before_shift = service.current_shift(user)
    before = service.report(NOW.date(), NOW.date())
    invoice = service.pay(order.ma_don, request_for(service, order, gia_tri_giam=15000), user)
    assert invoice.tien_thua == 654400
    assert invoice.tam_tinh.tong_thanh_toan == 345600
    assert service.get_order(order.ma_don).trang_thai == OrderStatus.DA_THANH_TOAN
    assert service.repository.table_status(order.ma_ban) == "TRONG"
    assert len(service.pending_orders()) == 2
    after_shift, after = service.current_shift(user), service.report(NOW.date(), NOW.date())
    assert after_shift.so_hoa_don == before_shift.so_hoa_don + 1
    assert after_shift.tien_mat == before_shift.tien_mat + 345600
    assert after_shift.tien_du_kien == before_shift.tien_du_kien + 345600
    assert after.tong_doanh_thu == before.tong_doanh_thu + 345600
    assert after.tong_giam_gia == before.tong_giam_gia + 15000
    assert service.get_invoice(invoice.ma_hoa_don) == invoice


def test_qr_payment_and_invoice_identity(service, user):
    order = service.pending_orders()[0]
    before = service.current_shift(user)
    invoice = service.pay(order.ma_don, request_for(service, order, PaymentMethod.CHUYEN_KHOAN_QR), user)
    after = service.current_shift(user)
    assert invoice.tien_khach_dua is None and invoice.tien_thua == 0
    assert after.tien_mat == before.tien_mat
    assert after.chuyen_khoan == before.chuyen_khoan + invoice.tam_tinh.tong_thanh_toan
    assert len({i.so_hoa_don for i in service.repository.invoices()}) == 93


@pytest.mark.parametrize("overrides,message", [
    ({"tien_khach_dua": 1000}, "không đủ"),
    ({"tien_khach_dua": None}, "không đủ"),
    ({"tong_du_kien": 1}, "thay đổi"),
    ({"phien_ban": 2}, "thay đổi"),
])
def test_invalid_payment_does_not_mutate(service, user, overrides, message):
    order = service.pending_orders()[0]
    before = service.repository.invoices()
    with pytest.raises(BillingError, match=message):
        service.pay(order.ma_don, request_for(service, order, **overrides), user)
    assert service.repository.invoices() == before
    assert service.get_order(order.ma_don).trang_thai == OrderStatus.CHO_THANH_TOAN
    assert service.repository.table_status(order.ma_ban) == "CHO_THANH_TOAN"


@pytest.mark.parametrize("overrides", [{"da_nhan_tien_qr": False}, {"tien_khach_dua": 1000000}])
def test_qr_requires_confirmation_and_no_cash(service, user, overrides):
    order = service.pending_orders()[0]
    with pytest.raises(BillingError):
        service.pay(order.ma_don, request_for(service, order, PaymentMethod.CHUYEN_KHOAN_QR, **overrides), user)


def test_duplicate_and_concurrent_payment(service, user):
    order = service.pending_orders()[0]
    request = request_for(service, order)
    def attempt(_):
        try: return service.pay(order.ma_don, request, user)
        except BillingError as exc: return exc.status
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(attempt, range(8)))
    assert sum(result == 409 for result in results) == 7
    assert len([i for i in service.repository.invoices() if i.ma_don == order.ma_don]) == 1


def test_transaction_rolls_back_all_writes(service, user, monkeypatch):
    order = service.pending_orders()[0]
    before = service.repository.invoices()
    def fail(_): raise RuntimeError("Lỗi trả bàn giả lập")
    monkeypatch.setattr(service.repository, "release_table", fail)
    with pytest.raises(RuntimeError): service.pay(order.ma_don, request_for(service, order), user)
    assert service.repository.invoices() == before
    assert service.get_order(order.ma_don) == order
    assert service.repository.table_status(order.ma_ban) == "CHO_THANH_TOAN"


def test_invoice_snapshot_cannot_change_with_order(service, user):
    order = service.pending_orders()[0]
    invoice = service.pay(order.ma_don, request_for(service, order), user)
    service.repository.save_order(order.model_copy(update={"so_ban": "Đổi tên"}))
    assert service.get_invoice(invoice.ma_hoa_don).don.so_ban == "B01"
    detached = service.get_invoice(invoice.ma_hoa_don)
    detached.don.cac_dot.clear()
    assert len(service.get_invoice(invoice.ma_hoa_don).don.cac_dot) == 2


def test_shift_open_duplicate_and_close(service):
    staff = CurrentUser(user_id=str(uuid4()), vai_tro=UserRole.THU_NGAN)
    opened = service.open_shift(OpenShiftRequest(tien_dau_ca=500000), staff)
    assert opened.tien_du_kien == 500000 and opened.so_hoa_don == 0
    with pytest.raises(BillingError, match="đang mở"): service.open_shift(OpenShiftRequest(tien_dau_ca=0), staff)
    closed = service.close_shift(opened.ca.ma_ca, CloseShiftRequest(tien_thuc_te=490000, ghi_chu="Thiếu 10.000"), staff)
    assert closed.chenh_lech == -10000 and closed.ca.ket_thuc is not None
    assert closed.ca.ghi_chu == "Thiếu 10.000" and service.current_shift(staff) is None
    assert len(service.list_shifts(staff)) == 1
    with pytest.raises(BillingError, match="đã chốt"): service.close_shift(closed.ca.ma_ca, CloseShiftRequest(tien_thuc_te=0), staff)
    assert service.open_shift(OpenShiftRequest(tien_dau_ca=0), staff).ca.ma_ca != opened.ca.ma_ca


def test_concurrent_shift_open(service):
    staff = CurrentUser(user_id=str(uuid4()), vai_tro=UserRole.THU_NGAN)
    def attempt(_):
        try: return service.open_shift(OpenShiftRequest(tien_dau_ca=0), staff)
        except BillingError as exc: return exc.status
    with ThreadPoolExecutor(max_workers=4) as executor: results = list(executor.map(attempt, range(4)))
    assert sum(result == 409 for result in results) == 3


def test_cannot_close_shift_with_pending_orders(service, user):
    shift = service.current_shift(user)
    with pytest.raises(BillingError, match="3 đơn"):
        service.close_shift(shift.ca.ma_ca, CloseShiftRequest(tien_thuc_te=0), user)
    assert service.current_shift(user).ca.ket_thuc is None
    for order in service.pending_orders(): service.pay(order.ma_don, request_for(service, order), user)
    summary = service.current_shift(user)
    result = service.close_shift(shift.ca.ma_ca, CloseShiftRequest(tien_thuc_te=summary.tien_du_kien + 20000), user)
    assert result.chenh_lech == 20000


def test_shift_ownership_and_requires_open_shift(service, user):
    other = CurrentUser(user_id=str(uuid4()), vai_tro=UserRole.QUAN_LY)
    shift = service.current_shift(user)
    with pytest.raises(BillingError, match="sở hữu"):
        service.close_shift(shift.ca.ma_ca, CloseShiftRequest(tien_thuc_te=0), other)
    order = service.pending_orders()[0]
    with pytest.raises(BillingError, match="mở ca"):
        service.pay(order.ma_don, request_for(service, order), other)
    service.open_shift(OpenShiftRequest(tien_dau_ca=0), other)
    with pytest.raises(BillingError, match="ca khác"):
        service.pay(order.ma_don, request_for(service, order), other)
    target = service.current_shift(other).ca.ma_ca
    payment = request_for(service, order).model_copy(update={
        "ma_ca_ban_giao": shift.ca.ma_ca, "ma_ca_nhan": target,
    })
    with pytest.raises(BillingError, match="Ca nhận"):
        service.pay(order.ma_don, payment.model_copy(update={"ma_ca_nhan": uuid4()}), other)
    invoice = service.pay(order.ma_don, payment, other)
    assert invoice.ma_ca == target and invoice.don.cac_dot == order.cac_dot
    assert service.current_shift(other).doanh_thu == payment.tong_du_kien
    assert service.current_shift(user).doanh_thu == shift.doanh_thu
    assert service.current_shift(user).don_cho_thanh_toan == shift.don_cho_thanh_toan - 1
    with pytest.raises(BillingError, match="trùng"):
        service.pay(order.ma_don, payment, user)


def test_report_reconciles_paid_invoices_and_top_items(service):
    report = service.report(NOW.date() - timedelta(days=30), NOW.date())
    invoices = service.repository.invoices()
    assert report.so_hoa_don == 92
    assert report.tong_doanh_thu == sum(i.tam_tinh.tong_thanh_toan for i in invoices)
    assert report.truoc_giam_gia - report.tong_giam_gia == report.sau_giam_gia
    assert report.sau_giam_gia + report.tong_vat == report.tong_doanh_thu
    assert sum(p.doanh_thu for p in report.theo_thoi_gian) == report.tong_doanh_thu
    assert sum(p.doanh_thu for p in report.theo_ca) == report.tong_doanh_thu
    assert sum(p.gia_tri for p in report.theo_phuong_thuc) == report.tong_doanh_thu
    assert sum(p.gia_tri for p in report.theo_nhom_mon) == report.truoc_giam_gia
    assert report.top_so_luong[0].ten_mon == "Bia hơi Hà Nội (cốc)"
    assert report.top_doanh_thu[0].ten_mon == "Bò xào rau muống"
    assert not any("Mực" in p.ten_mon for p in report.top_so_luong)
    beer_qty = sum(item.so_luong for i in invoices for batch in i.don.cac_dot for item in batch.items if item.ten_mon == "Bia hơi Hà Nội (cốc)")
    assert report.top_so_luong[0].so_luong == beer_qty


def test_report_date_month_filter_and_empty(service):
    daily = service.report(NOW.date() - timedelta(days=1), NOW.date() - timedelta(days=1))
    assert daily.so_hoa_don == 3 and len(daily.theo_thoi_gian) == 1
    monthly = service.report(NOW.date() - timedelta(days=30), NOW.date(), "thang")
    assert [p.nhan for p in monthly.theo_thoi_gian] == ["2026-11", "2026-12"]
    assert sum(p.so_hoa_don for p in monthly.theo_thoi_gian) == 92
    empty = service.report(NOW.date() + timedelta(days=1), NOW.date() + timedelta(days=1))
    assert empty.so_hoa_don == empty.trung_binh_hoa_don == empty.tong_doanh_thu == 0
    assert empty.top_so_luong == [] and all(p.ty_le == 0 for p in empty.theo_nhom_mon)
    with pytest.raises(BillingError): service.report(NOW.date(), NOW.date() - timedelta(days=1))
    with pytest.raises(BillingError): service.report(NOW.date() - timedelta(days=4000), NOW.date())


def test_report_excludes_unsuccessful_invoice():
    original = create_mock_repository(NOW)
    invoice = original.invoices()[0]
    repo = MockBillingRepository([], [invoice.model_copy(update={"trang_thai": "DA_HUY"})], [])
    report = BillingService(repo).report(NOW.date() - timedelta(days=30), NOW.date())
    assert report.so_hoa_don == 0


def test_date_filter_uses_vietnam_day():
    original = create_mock_repository(NOW)
    invoice = original.invoices()[0].model_copy(update={"thoi_gian": datetime(2026, 12, 11, 18, 30, tzinfo=timezone.utc)})
    service = BillingService(MockBillingRepository([], [invoice], []))
    assert service.report(NOW.date(), NOW.date()).so_hoa_don == 1
    assert service.report(NOW.date() - timedelta(days=1), NOW.date() - timedelta(days=1)).so_hoa_don == 0


def test_invoice_search_and_payment_filters(service):
    rows = service.list_invoices("b01", NOW.date() - timedelta(days=2), NOW.date() - timedelta(days=1), PaymentMethod.TIEN_MAT)
    assert len(rows) == 2 and all(i.don.so_ban == "B01" for i in rows)
    assert service.list_invoices(rows[0].so_hoa_don.lower()) == [rows[0]]
    assert service.list_invoices("không tồn tại") == []
    with pytest.raises(BillingError): service.get_order(uuid4())
    with pytest.raises(BillingError): service.get_invoice(uuid4())


@pytest.fixture
def api(service):
    secret = secrets.token_urlsafe(48)
    config = Settings(_env_file=None, supabase_jwt_secret=secret)
    def token(role="THU_NGAN", **overrides):
        # JWT thật đi qua decode_supabase_jwt, không override xác thực.
        real_now = datetime.now(timezone.utc)
        body = {"sub": str(DEMO_CASHIER_ID), "aud": "authenticated", "exp": int((real_now + timedelta(hours=1)).timestamp()),
                "app_metadata": {"vai_tro": role, "ma_nv": str(DEMO_CASHIER_ID)}}
        body.update(overrides)
        return {"Authorization": "Bearer " + jwt.encode(body, secret, algorithm="HS256")}
    app.dependency_overrides[get_settings] = lambda: config
    app.dependency_overrides[get_billing_service] = lambda: service
    with TestClient(app) as client:
        yield client, token
    app.dependency_overrides.pop(get_settings, None)
    app.dependency_overrides.pop(get_billing_service, None)


@pytest.mark.parametrize("path", ["/billing/orders", "/billing/settings", "/billing/invoices", "/billing/shifts", "/billing/shifts/current", "/reports/summary"])
def test_api_requires_auth_and_role(api, path):
    client, token = api
    assert client.get("/api/v1" + path).status_code == 401
    assert client.get("/api/v1" + path, headers=token("PHUC_VU")).status_code == 403
    assert client.get("/api/v1" + path, headers=token("BEP_QUAY_BIA")).status_code == 403
    assert client.get("/api/v1" + path, headers=token()).status_code == 200
    assert client.get("/api/v1" + path, headers=token("QUAN_LY")).status_code == 200


def test_api_invalid_expired_and_wrong_audience_tokens(api):
    client, token = api
    assert client.get("/api/v1/billing/orders", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/api/v1/billing/orders", headers=token(exp=1)).status_code == 401
    assert client.get("/api/v1/billing/orders", headers=token(aud="wrong")).status_code == 401


def test_api_mutations_require_auth_and_cashier_role(api):
    client, token = api
    headers = token()
    order = client.get("/api/v1/billing/orders", headers=headers).json()[0]
    quote = client.post(f"/api/v1/billing/orders/{order['ma_don']}/quote", headers=headers, json={}).json()
    shift = client.get("/api/v1/billing/shifts/current", headers=headers).json()
    requests = [
        (f"/api/v1/billing/orders/{order['ma_don']}/quote", {}),
        (f"/api/v1/billing/orders/{order['ma_don']}/pay", {"phuong_thuc": "TIEN_MAT", "tien_khach_dua": 500000, "tong_du_kien": quote["tong_thanh_toan"], "phien_ban": quote["phien_ban"]}),
        ("/api/v1/billing/shifts", {"tien_dau_ca": 0}),
        (f"/api/v1/billing/shifts/{shift['ca']['ma_ca']}/close", {"tien_thuc_te": 0}),
    ]
    for path, body in requests:
        assert client.post(path, json=body).status_code == 401
        assert client.post(path, headers=token("PHUC_VU"), json=body).status_code == 403
    assert len(client.get("/api/v1/billing/orders", headers=headers).json()) == 3


@pytest.mark.parametrize("body", [
    {"tien_khach_dua": -1}, {"tien_khach_dua": 1.5}, {"tien_khach_dua": True},
    {"tien_khach_dua": 1000000000001}, {"da_nhan_tien_qr": "true"},
])
def test_payment_amount_and_confirmation_strict_schema(body):
    values = {"phuong_thuc": "TIEN_MAT", "tong_du_kien": 0, "phien_ban": 1, **body}
    with pytest.raises(ValidationError): PaymentRequest(**values)


def test_api_cash_and_qr_payment_and_report_flow(api):
    client, token = api
    headers = token()
    prefix = "/api/v1"
    orders = client.get(prefix + "/billing/orders", headers=headers).json()
    before = client.get(prefix + "/reports/summary", headers=headers, params={"tu_ngay": "2026-12-12", "den_ngay": "2026-12-12"}).json()
    total = 0
    for order, method in zip(orders, PaymentMethod):
        path = prefix + f"/billing/orders/{order['ma_don']}"
        assert client.get(path, headers=headers).json()["so_ban"] == order["so_ban"]
        quote_res = client.post(path + "/quote", headers=headers, json={"gia_tri_giam": 5000})
        assert quote_res.status_code == 200
        quote = quote_res.json()
        body = {"gia_tri_giam": 5000, "phuong_thuc": method.value,
                "tien_khach_dua": 1000000 if method == PaymentMethod.TIEN_MAT else None,
                "da_nhan_tien_qr": method == PaymentMethod.CHUYEN_KHOAN_QR,
                "tong_du_kien": quote["tong_thanh_toan"], "phien_ban": quote["phien_ban"]}
        response = client.post(path + "/pay", headers=headers, json=body)
        assert response.status_code == 201, response.text
        invoice = response.json()
        total += invoice["tam_tinh"]["tong_thanh_toan"]
        assert client.get(prefix + "/billing/invoices/" + invoice["ma_hoa_don"], headers=headers).json() == invoice
        assert client.post(path + "/pay", headers=headers, json=body).status_code == 409
        assert client.get(path, headers=headers).json()["trang_thai"] == "DA_THANH_TOAN"
    after = client.get(prefix + "/reports/summary", headers=headers, params={"tu_ngay": "2026-12-12", "den_ngay": "2026-12-12"}).json()
    assert after["tong_doanh_thu"] == before["tong_doanh_thu"] + total
    assert len(client.get(prefix + "/billing/orders", headers=headers).json()) == 1


def test_api_validation_and_not_found(api):
    client, token = api
    headers = token()
    order = client.get("/api/v1/billing/orders", headers=headers).json()[0]
    for body in ({"vat_phan_tram": 101}, {"gia_tri_giam": -5}, {"gia_tri_giam": 1.5}, {"loai_giam_gia": "PHAN_TRAM", "gia_tri_giam": 101}):
        res = client.post(f"/api/v1/billing/orders/{order['ma_don']}/quote", headers=headers, json=body)
        assert res.status_code == 422 and "không hợp lệ" in res.json()["detail"]
    assert client.get("/api/v1/billing/orders/not-a-uuid", headers=headers).status_code == 422
    assert client.get(f"/api/v1/billing/invoices/{uuid4()}", headers=headers).status_code == 404
    assert client.get("/api/v1/reports/summary?tu_ngay=2026-12-12&den_ngay=2026-12-01", headers=headers).status_code == 400
    assert client.get("/api/v1/reports/summary?tu_ngay=not-a-date", headers=headers).status_code == 422
    assert client.get("/api/v1/reports/summary?nhom=wrong", headers=headers).status_code == 422
    assert client.post("/api/v1/billing/shifts", headers=headers, json={"tien_dau_ca": -1}).status_code == 422
    assert client.post("/api/v1/billing/shifts", headers=headers, json={"tien_dau_ca": 1.5}).status_code == 422


def test_api_close_pending_then_close_and_reopen(api):
    client, token = api
    headers = token()
    shift = client.get("/api/v1/billing/shifts/current", headers=headers).json()
    path = f"/api/v1/billing/shifts/{shift['ca']['ma_ca']}/close"
    assert client.post(path, headers=headers, json={"tien_thuc_te": 0}).status_code == 409
    assert client.post("/api/v1/billing/shifts", headers=headers, json={"tien_dau_ca": 0}).status_code == 409
    for order in client.get("/api/v1/billing/orders", headers=headers).json():
        quote = client.post(f"/api/v1/billing/orders/{order['ma_don']}/quote", headers=headers, json={}).json()
        assert client.post(f"/api/v1/billing/orders/{order['ma_don']}/pay", headers=headers, json={
            "phuong_thuc": "CHUYEN_KHOAN_QR", "da_nhan_tien_qr": True,
            "tong_du_kien": quote["tong_thanh_toan"], "phien_ban": quote["phien_ban"],
        }).status_code == 201
    summary = client.get("/api/v1/billing/shifts/current", headers=headers).json()
    closed = client.post(path, headers=headers, json={"tien_thuc_te": summary["tien_du_kien"] - 10000, "ghi_chu": "Kiểm đếm"})
    assert closed.status_code == 200 and closed.json()["chenh_lech"] == -10000
    assert client.get("/api/v1/billing/shifts/current", headers=headers).json() is None
    assert client.post("/api/v1/billing/shifts", headers=headers, json={"tien_dau_ca": 100000}).status_code == 201
    assert len(client.get("/api/v1/billing/shifts", headers=headers).json()) == 32


def test_m4_migration_draft_only_creates_owned_tables():
    sql = (Path(__file__).resolve().parents[2] / "supabase/migrations/004_m4_billing_reports.sql").read_text(encoding="utf-8")
    assert sql.count("CREATE TABLE public.") == 2
    assert "CREATE TABLE public.hoa_don" in sql and "CREATE TABLE public.ca_lam_viec" in sql
    assert "payment_method" in sql and "ma_don UUID NOT NULL UNIQUE" in sql
    assert "TODO FK" in sql and "ENABLE ROW LEVEL SECURITY" in sql
