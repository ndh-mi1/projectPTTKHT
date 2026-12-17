# Nhật ký Lỗi & Quan sát Tích hợp (`BugLog.md`)

Mọi lỗi thật phát hiện trong quá trình phát triển hoặc playtest chéo cần ghi đủ 6 cột và gắn kèm test hồi quy hoặc phương án xử lý tương ứng.

| Mã | Mô tả triệu chứng | Nguyên nhân gốc (Root Cause) | Cách khắc phục & File sửa | Test hồi quy | Người xử lý / Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BUG-01` | Chạy `test_m3_menu_kds.py` lần đầu báo `AssertionError` đếm nhầm số lượng phiếu KDS (`2 != 1`, `4 != 1`) | `LocalSQLiteM2Repository` tự động seed sẵn đơn demo `DPV-DEMO-001` & `DPV-DEMO-002` vào cùng file DB | Cập nhật assertion lọc chính xác theo `ma_don` và `ma_phieu` mục tiêu trong `backend/tests/test_m3_menu_kds.py` | `test_m3_imenu_kds_contract_split_idempotent_and_stock_tracking`, `test_m3_station_fsm_and_qt2_out_of_stock_edge_case` | Long — Đã đóng (PR #5) |
| `INT-01` | `M2OrderService` trong `backend/app/modules/m2_orders_service/router.py` mặc định khởi tạo `M2MenuKdsAdapter` nội bộ thay vì inject `get_m3_service()` | Chờ PR #5 (M3) merge trước khi nối DI ở router M2 | Giữ ranh giới Single-Writer không sửa đè M2; khi kiểm thử tích hợp truyền `menu_kds_service=m3_service` trực tiếp và xác nhận khớp 100% | `test_m2_to_m3_cross_module_integration_and_sync` | Long — Đã kiểm chứng tích hợp |
| `INT-02` | Ở chế độ local demo, đơn vừa `request-checkout` ở M2 chưa tự hiện sang `/api/v1/billing/orders` của M4 | M4 sử dụng `MockBillingRepository` trong bộ nhớ độc lập với file SQLite `bia_hoi_m1_local.db` của M1–M3 (`data_source: "mock"`) | Giữ nguyên kiến trúc mô phỏng M4 của Gói D; ghi rõ trong `QA_Cheo.md` và `README.md` để demo luồng M4 trên dữ liệu mock của M4 | `qa_cheo_verify.py` (`PT-04`) + `58` test M4 PASS | Long (QA Chéo) — Ghi nhận hạn chế phạm vi |
