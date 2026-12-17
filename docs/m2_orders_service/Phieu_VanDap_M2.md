# Phiếu Chuẩn bị Vấn đáp — Module 2 (Gói B: Nguyễn Công Huy — MSSV 202418914)

> Tài liệu chuẩn bị theo `docs/shared/Rubric_Mapping.md` cho phần bảo vệ đồ án MI3120 (Phân tích Thiết kế Hệ thống — ĐHBK Hà Nội).

---

## 1. Tóm tắt Phạm vi & Đóng góp Gói B (25%)
- **Phân hệ làm từ A–Z:** Phân hệ 2 — Phục vụ tại bàn, Gọi món nhiều đợt (`2.1`–`2.4`):
  - `supabase/migrations/002_m2_orders_service.sql` (4 bảng Single-Writer: `don_phuc_vu`, `don_phuc_vu_ban`, `chi_tiet_order`, `lich_su_ban` + partial unique index `uq_m2_qt1_ban_dang_mo` + 3 Trigger + RLS + Realtime).
  - `backend/app/modules/m2_orders_service/` (`models.py`, `schemas.py`, `repository.py` dual-mode SQLite/Supabase, `service.py` implement `IOrderService`, `router.py` 15 endpoints).
  - `frontend/src/app/(dashboard)/service/page.tsx` & `frontend/src/lib/m2Api.ts`.
  - `backend/tests/test_m2_orders_service.py` (kiểm thử tự động đủ QT1, QT2, QT3, Manager Override, Chuyển/Gộp/Tách, `IOrderService`).
- **Nhiệm vụ chung Gói B:** Khảo sát 4 phần mềm (iPOS, CukCuk, Sapo FnB, KiotViet), Cây phân cấp chức năng 3 cấp (BFD), 5 đặc thù quán bia hơi & Glossary, ghép **Use Case tổng** & **Analysis/Design Class tổng** toàn hệ thống (4 phân hệ).

---

## 2. Điểm đặt Breakpoint Demo Vấn đáp (Code Walkthrough)
1. **Breakpoint 1 — Cố định đơn giá `QT3` & kiểm tra `QT2` khi gọi món theo đợt:**
   - File: `backend/app/modules/m2_orders_service/service.py` → hàm `M2OrderService.add_order_round()` (dòng kiểm tra `get_menu_item_snapshot`, trừ tồn `so_luong_con_lai`, gán `don_gia_tai_thoi_diem_goi = snap["don_gia"]` và gọi `dispatch_order_items` tách sang `QUAY_BIA` / `BEP_NONG`).
2. **Breakpoint 2 — Inline Manager Override khi hủy món đã chế biến (`2.3`):**
   - File: `backend/app/modules/m2_orders_service/service.py` → hàm `M2OrderService.cancel_order_item()` & `_verify_manager_override()`: minh chứng rõ phân nhánh `CHO_CHE_BIEN` (Phục vụ hủy trực tiếp) vs `DANG_LAM`/`DA_RA_MON` (bắt buộc xác thực vai trò `QUAN_LY` và lưu vết `nguoi_duyet_huy`, `ly_do_huy`, `thoi_gian_huy`).
3. **Breakpoint 3 — Tách đơn thanh toán tại chỗ mà vẫn giữ vững `QT1` (`2.4`):**
   - File: `backend/app/modules/m2_orders_service/service.py` → hàm `M2OrderService.split_table_or_order()`: tạo đơn con `trang_thai = CHO_THANH_TOAN`, gán `don_goc_id = source.ma_don`, `ma_ban_ids = []` (không vi phạm `uq_m2_qt1_ban_dang_mo`).

---

## 3. Kịch bản Live OCP (Mở rộng Không sửa Lõi)
- **Tình huống thầy hỏi:** *"Nếu nhà hàng mở thêm trạm thứ 3 là Quầy Tráng miệng / Hoa quả (`QUAY_HOA_QUA`) hoặc đổi cách gửi thông báo bếp từ Supabase Realtime sang máy in bill nhiệt LAN thì Module 2 phải sửa bao nhiêu?"*
- **Câu trả lời chuẩn kiến trúc:**
  - `M2OrderService` **KHÔNG** phụ thuộc trực tiếp vào lớp cài đặt bên trong M3 mà chỉ phụ thuộc vào giao diện đóng băng `IMenuKdsService` (`backend/app/contracts/menu_kds.py`) theo đúng nguyên lý **Subsystem Proxy / Interface** (Bài 10–12).
  - Khi bổ sung máy in nhiệt hoặc thay đổi cài đặt KDS, chỉ cần inject một class mới implement `IMenuKdsService` vào `M2OrderService(repo, table_auth_service, menu_kds_service=...)` — **không phải sửa 1 dòng logic nào** trong `add_order_round()`.

---

## 4. Kịch bản Fault Injection (Thử lỗi & Khả năng Chịu lỗi)
1. **Tiêm lỗi vi phạm QT1 (Mở trùng bàn đang có khách):**
   - Gọi `POST /api/v1/orders/open` với `ma_ban` đang ở `DANG_PHUC_VU` → ứng dụng trả `409 Conflict` ngay tại tầng Service; đồng thời ở tầng CSDL có `uq_m2_qt1_ban_dang_mo` (`UNIQUE INDEX WHERE dang_phuc_vu = TRUE`) chặn tuyệt đối race condition (giải quyết xung đột Use Case — Bước 9 Bài 13).
2. **Tiêm lỗi vi phạm QT2 (Gọi món đã hết hàng):**
   - Gọi `POST /api/v1/orders/{id}/rounds` với món có `con_mon = FALSE` hoặc gọi vượt `so_luong_con_lai` → bị chặn `409 Conflict` toàn bộ đợt gọi, không tạo phiếu KDS rác.
3. **Tiêm lỗi vượt quyền hủy món (Gian lận hủy món đã bưng ra):**
   - Dùng token `PHUC_VU` gọi `POST /cancel` trên món `DANG_LAM` / `DA_RA_MON` mà bỏ trống tài khoản Quản lý hoặc nhập tài khoản `THU_NGAN` → bị chặn `403 Forbidden`; đồng thời tầng PostgreSQL có trigger `trg_m2_guard_cancel_approval` kiểm tra lại `vai_tro = 'QUAN_LY'` (phòng thủ nhiều lớp theo Slide 15 Bài 6b).

---

## 5. Câu hỏi Lý thuyết MI3120 Thầy Hay Hỏi & Cách Trả lời
1. **Tại sao phải tách bảng `don_phuc_vu_ban` thay vì đặt `ma_ban` thẳng trong `don_phuc_vu`?**
   - Áp dụng **Quy tắc 6 (Bài 4 — ER Kinh điển → ER Hạn chế)**: Trong quán bia hơi, 1 đơn phục vụ có thể gộp nhiều bàn (VD `SV02 + SV03`), và 1 bàn qua thời gian phục vụ nhiều đơn → quan hệ `M–N`. Tách thực thể trung gian `don_phuc_vu_ban` kết hợp partial unique index `WHERE dang_phuc_vu = TRUE` vừa thỏa chuẩn 3NF, vừa hỗ trợ gộp nhiều bàn, vừa cưỡng chế cứng `QT1`.
2. **Tại sao trong `chi_tiet_order` lại lưu thêm `ten_mon_snapshot`, `don_gia_tai_thoi_diem_goi`, `thanh_tien`? Có vi phạm 3NF không?**
   - Theo **Slide 13 Bài 6b (Thiết kế các phi chuẩn)**: Đây là **phi chuẩn hóa có chủ đích** (thỏa hiệp giữa logic thuần và yêu cầu nghiệp vụ/hiệu năng): `don_gia_tai_thoi_diem_goi` là bắt buộc theo **QT3** (lịch sử giá tại thời điểm gọi, không phụ thuộc hàm bắc cầu vào giá hiện tại trên `mon_an`), còn `thanh_tien` là `GENERATED ALWAYS AS ... STORED` đảm bảo không phát sinh dị thường cập nhật.
3. **Tại sao trong Sequence Diagram không vẽ mũi tên đi ra từ `<<Interface>> IMenuKdsService`?**
   - Đúng quy tắc **Slide 8 Bài 11 (Use-Case Design)**: Interface chỉ là bản đặc tả hành vi nên **chỉ nhận tin nhắn**, không thể khởi phát tin nhắn đi ra (*Invalid message*). Muốn vẽ tương tác bên trong hệ thống con phải dùng **`<<subsystem proxy>>`** (Slide 7 Bài 12).
