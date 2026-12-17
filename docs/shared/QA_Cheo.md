# Kịch bản Playtest / QA Chéo (`QA_Cheo.md`)

- **Người thực hiện:** Nguyễn Hoàng Long (Gói C — `202418938`) kiểm thử chéo 4 phân hệ tại commit `c6b23ad` (`main`) ngày `2026-12-18`.
- **Phạm vi & Cách chạy:** Khởi chạy đồng thời 4 router trên FastAPI `TestClient(app)` (kiểm tra OpenAPI `57` endpoints không xung đột route, luồng M1→M2→M3 dùng chung SQLite `tmp_path`, luồng M4 chạy trên `MockBillingRepository` theo cấu hình mặc định của Gói D).

| ID | Phân hệ / Luồng kiểm tra | Bước thao tác thực tế | Kết quả kỳ vọng | Kết quả thực tế | Ghi chú / Liên kết BugLog |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `PT-01` | M1 → M2 (Mở bàn từ bàn trống) | `1. Đăng nhập phucvu01 -> GET /tables -> POST /orders/open trên bàn SV02 (TRONG)` | Bàn chuyển `DANG_PHUC_VU`, sinh `don_phuc_vu` | **PASS** | `201 Created` (`DPV-20261217-001`), `SV02` chuyển `DANG_PHUC_VU` |
| `PT-02` | M2 → M3 (Gọi món nhiều đợt & tách 2 trạm) | `1. POST /orders/{id}/rounds gọi 2 Bia hơi + 1 Bò xào (ghi chú "Ít cay") -> GET /kds/tickets` | Bia vào `QUAY_BIA`, Bò xào vào `BEP_NONG` | **PASS** | `201 Created`; tách đúng `1` phiếu `QUAY_BIA` + `1` phiếu `BEP_NONG` (ghi chú nguyên vẹn) |
| `PT-03` | M3 (Quầy bia 1 chạm & Báo hết món QT2) | `1. bep01 PATCH bia -> DA_RA_MON; PATCH bò xào -> HET_MON -> phucvu01 gọi lại bò xào` | Bia ra món 1 chạm; `HET_MON` khóa `con_mon=FALSE`; M2 bị chặn gọi thêm | **PASS** | Bia `200 OK`; `HET_MON` `200 OK`; M2 gọi lại bị chặn `409 Conflict` |
| `PT-04` | M2 → M4 (Chuyển bàn → Chờ thanh toán → Thu ngân QR & Báo cáo) | `1. M2 transfer + request-checkout -> thungan01 mở ca -> quote -> pay QR -> GET /reports/summary` | M2 chuyển bàn & `CHO_THANH_TOAN`; M4 tạo hóa đơn & ghi nhận doanh thu | **PASS** *(có lưu ý tách nguồn dữ liệu M4)* | M2 `200 OK`; M4 mở ca `201`, QR pay `201` (`335,000đ`), báo cáo `200` (xem `INT-02` trong `BugLog.md`) |
