# Ma trận Kiểm thử Tự động (`MaTran_Test.md`)

> Số liệu bên dưới luôn được ghi nhận từ kết quả chạy lệnh thực tế trong repo (không ước lượng).

- **Lệnh chạy gần nhất (PR 1):** Kiểm tra tĩnh SQL migration `003_m3_menu_kds.sql` & `005_seed.sql` (Python 3.14.5)
- **Tổng kết:** SQL static validation **PASS** (`3` bảng M3, `4` function/trigger, `10` bàn M1, `15` món M3 `don_gia` từ `10,000`–`280,000`); `pytest` chưa chạy do môi trường local chưa cài `fastapi`/`pytest` (sẽ cài `.venv` và chạy đầy đủ ở PR 2).

| Nhóm / Module | File Test | Số test | Trạng thái | Nghiệp vụ & Biên kiểm chứng |
| :--- | :--- | :---: | :---: | :--- |
| Khung Stage 1 (Gói A) | `backend/tests/test_stage1_scaffold.py` | 4 | CHƯA CHẠY (thiếu `fastapi`/`pytest` local) | Health endpoint, OpenAPI 4 module, Auth 401, SQL enums & M1 objects |
| SQL Migration & Seed M3 (Gói C) | `supabase/migrations/003_m3_menu_kds.sql`, `005_seed.sql` | 1 | PASS (kiểm tra tĩnh) | UTF-8, khớp enum `000`, `don_gia > 0` (`15/15` món), đủ Trigger/Index/RLS |
| Module 3: Thực đơn & KDS (Gói C) | `backend/tests/test_m3_menu_kds.py` | — | KẾ HOẠCH (PR 2) | CRUD & giá > 0, RBAC 403, `IMenuKdsService` (QT2 & tách 2 trạm), FSM KDS, `so_luong_con_lai` |
