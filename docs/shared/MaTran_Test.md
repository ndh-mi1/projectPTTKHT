# Ma trận Kiểm thử Tự động (`MaTran_Test.md`)

> Số liệu bên dưới được ghi nhận trực tiếp từ kết quả chạy lệnh thực tế trên repo (không ước lượng).

- **Lệnh chạy gần nhất:** `cd backend; .\.venv\Scripts\python.exe -m pytest -v`
- **Tổng kết:** **`74/74 PASS`** (`5` test suites, `0` lỗi, `21.00s`) — Xác minh ngày `2026-12-18` (nền `main` commit `c6b23ad`).

| Nhóm / Module | File Test | Số test | Trạng thái | Nghiệp vụ & Biên kiểm chứng |
| :--- | :--- | :---: | :---: | :--- |
| Khung Stage 1 (Gói A) | `backend/tests/test_stage1_scaffold.py` | 4 | PASS | Health endpoint, OpenAPI 4 module (`57` paths), Auth 401, SQL enums & M1 objects |
| Module 1: Bàn, Đặt bàn & Auth (Gói A) | `backend/tests/test_m1_tables_auth.py` | 3 | PASS | UC01 Login/Lockout/RBAC, UC02 Khu vực/Bàn CRUD, UC03 Đặt bàn & Quá hạn 15 phút |
| Module 2: Phục vụ bàn & Gọi món (Gói B) | `backend/tests/test_m2_orders_service.py` | 4 | PASS | SQL 002, Mở bàn QT1, Gọi món nhiều đợt QT2/QT3, Sửa/Hủy có Quản lý duyệt, Chuyển/Gộp/Tách & `IOrderService` |
| Module 3: Thực đơn & KDS (Gói C) | `backend/tests/test_m3_menu_kds.py` | 5 | PASS | CRUD & `don_gia > 0`, `ON DELETE RESTRICT`, RBAC (`401`/`403`), `IMenuKdsService` idempotent & `so_luong_con_lai`, FSM `QUAY_BIA` 1 chạm vs `BEP_NONG`, QT2 `HET_MON` không hủy phiếu cũ, đồng bộ live M2 ↔ M3 |
| Module 4: Thu ngân & Báo cáo (Gói D) | `backend/tests/test_m4_billing_reports.py` | 58 | PASS | Tính tiền/giảm giá/VAT làm tròn nửa lên, Tiền mặt/QR, chống thanh toán trùng/song song, chốt ca, báo cáo doanh thu, RBAC & SQL 004 |

*(Lưu ý: Frontend M4 có thêm `frontend/tests/m4/api.test.mjs` trong repo; chưa chạy `node --test` trên máy kiểm thử vì máy local không cài Node.js.)*
