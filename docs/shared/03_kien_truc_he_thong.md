# Chương 3, Chương 4 (4.1, 4.3) & Chương 5 (5.1): Kiến trúc Hệ thống, Giao thức Giao tiếp và Thiết kế Kiểm soát

**Dự án:** Hệ thống Quản lý Phục vụ Bàn tại Nhà hàng Bia hơi (Nhóm 11 — MI3120)  
**Phụ trách biên soạn:** Nguyễn Đình Huy (MSSV: 202418918) — Thành viên Role A

---

## 3.1. Kiến trúc hệ thống và Sơ đồ Gói (Package Diagram)

### 3.1.1. Kiến trúc Web phân tầng 3 lớp

Hệ thống được thiết kế theo kiến trúc **Client–Server 3 tầng** (Layered Architecture chuẩn Bài 5 MI3120), kết hợp phong cách **Modular Monolith** ở Backend để đảm bảo tốc độ phản hồi nhanh tại nhà hàng đồng thời giữ ranh giới sạch sẽ giữa 4 phân hệ làm việc song song:

1. **Tầng Trình diễn (Presentation Layer — Next.js 16 App Router):**
   - Đảm nhiệm hiển thị giao diện theo nhóm người dùng (`auth`, `tables`, `reservations`, `staff`, `service`, `kds`, `menu`, `cashier`, `reports`).
   - Toàn bộ trang nghiệp vụ bọc trong `AppShell.tsx` để thống nhất thanh điều hướng và kiểm tra vai trò truy cập ở phía client.
   - Giao tiếp về Backend qua `lib/apiClient.ts` (tự động gắn header `Authorization: Bearer <token>`) và lắng nghe sự kiện đồng bộ trực tiếp từ `lib/supabase.ts`.

2. **Tầng Nghiệp vụ (Application Layer — FastAPI Modular Monolith):**
   - Mount toàn bộ 4 module tại tiền tố `/api/v1` trong `backend/app/main.py`.
   - Chia cấu trúc thành `core/` (cấu hình, giải mã JWT, kiểm tra RBAC), `contracts/` (4 interface Python `Protocol` đóng băng), `proxies/` (giao tiếp dịch vụ xác thực ngoài) và 4 gói nghiệp vụ `m1_tables_auth`, `m2_orders_service`, `m3_menu_kds`, `m4_billing_reports`.

3. **Tầng Dữ liệu & Thời gian thực (Data & Realtime Layer — Supabase Cloud):**
   - Lưu trữ tập trung trên **PostgreSQL 15**, khởi tạo qua chuỗi migration có thứ tự từ `000_shared_enums.sql` (7 kiểu ENUM dùng chung) đến `001..004` cho từng module.
   - Áp dụng **Row Level Security (RLS)** trực tiếp trên bảng và hàm RPC bảo vệ giao dịch nguyên tử (`SECURITY DEFINER`).
   - Cung cấp dịch vụ **Supabase Auth** (GoTrue) và **Supabase Realtime** (PostgreSQL CDC WebSocket).

### 3.1.2. Sơ đồ Gói và Quy tắc không phụ thuộc vòng (DAG)

![Hình 1: Kiến trúc Phân tầng & Sơ đồ Gói Hệ thống](../m1_tables_auth/images/fig_01_architecture.png)

Để tuân thủ nguyên tắc **không có phụ thuộc vòng (Acyclic Dependencies)** trong thiết kế gói (Bài 8 & Bài 10 MI3120):
- Gói `contracts/` giữ 4 interface trừu tượng (`ITableAuthService`, `IOrderService`, `IMenuKdsService`, `IBillingReportService`) và không phụ thuộc vào bất kỳ module nghiệp vụ nào.
- Các module `M1..M4` tuyệt đối **không import chéo mã nội bộ** (`repository.py`, `models.py`) của nhau. Khi `M2` cần kiểm tra bàn trống hoặc đổi trạng thái bàn, `M2` gọi thông qua hợp đồng `ITableAuthService` do `M1` cài đặt; tương tự `M4` thu ngân gọi `IOrderService` để đọc tạm tính và đóng đơn sau thanh toán.
- Kết nối tới dịch vụ xác thực bên ngoài được cô lập trong **`<<subsystem proxy>> SupabaseAuthProxy`** (`backend/app/proxies/supabase_auth_proxy.py`), giúp phần nghiệp vụ cốt lõi `M1TableAuthService` không phụ thuộc cứng vào định dạng HTTP riêng của GoTrue.

---

## 4.1. Thiết kế giao diện người dùng tổng thể

Giao diện hệ thống được thiết kế theo nguyên tắc **đơn giản, tương phản cao, thao tác một chạm** phù hợp với môi trường nhà hàng bia hơi nhiều tiếng ồn và ánh sáng phức tạp:
- **Khung `AppShell` thống nhất:** Thanh điều hướng bên trái hiển thị rõ tên người dùng đang đăng nhập, vai trò (`QUAN_LY`, `PHUC_VU`, `BEP_QUAY_BIA`, `THU_NGAN`) và lọc động các mục menu theo quyền để nhân viên không bị rối mắt.
- **Điều hướng mặc định sau đăng nhập (`ROLE_DEFAULT_REDIRECT`):**
  - `PHUC_VU` -> `/tables` (Sơ đồ bàn)
  - `BEP_QUAY_BIA` -> `/kds` (Màn hình Bếp / Quầy bia)
  - `THU_NGAN` -> `/cashier` (Thu ngân)
  - `QUAN_LY` -> `/tables` (Sơ đồ bàn & toàn quyền quản trị)
- **Mã màu trạng thái bàn nhất quán:** Toàn bộ ứng dụng sử dụng 4 trạng thái chuẩn từ `table_status` (`TRONG` — Trống, `DANG_PHUC_VU` — Đang phục vụ, `DA_DAT` — Đã đặt, `CHO_THANH_TOAN` — Chờ thanh toán) kết hợp nhãn chữ rõ ràng để tránh nhầm lẫn ngay cả trên màn hình độ sáng cao.

---

## 4.3. Giao thức giao tiếp REST API và 4 Kênh Realtime

### 4.3.1. Chuẩn giao tiếp REST API (`/api/v1/*`)

| Thành phần | Quy ước thiết kế trong dự án |
| :--- | :--- |
| **Base Prefix** | `/api/v1` cho toàn bộ API nghiệp vụ; `/health` cho kiểm tra sống hệ thống. |
| **Xác thực** | Header `Authorization: Bearer <access_token>` (JWT ký `HS256` hoặc `ES256` do Supabase Auth hoặc chế độ Local cấp). |
| **Định dạng dữ liệu** | `application/json` (UTF-8), kiểm tra đầu vào bằng **Pydantic v2** DTOs (`schemas.py`). |
| **Chuẩn mã phản hồi** | `200 OK`, `201 Created`, `204 No Content`; lỗi nghiệp vụ trả JSON `{"detail": "..."}` với các mã `400` (dữ liệu sai), `401` (chưa đăng nhập/token hết hạn), `403` (sai vai trò/tài khoản bị khóa), `404` (không tìm thấy), `409` (xung đột trạng thái bàn hoặc lịch đặt), `423` (khóa tạm đăng nhập). |

### 4.3.2. Thiết kế 4 Kênh Supabase Realtime

Thay vì polling liên tục gây nghẽn máy trạm, Frontend đăng ký lắng nghe các kênh `postgres_changes` của Supabase Realtime theo từng phân hệ:

| Tên kênh Realtime | Bảng PostgreSQL theo dõi | Phân hệ đăng ký | Mục đích đồng bộ |
| :--- | :--- | :--- | :--- |
| `table-status-updates` | `public.ban`, `public.dat_ban` | M1 (`/tables`, `/reservations`), M2, M4 | Cập nhật tức thì trạng thái Trống/Đang phục vụ/Đã đặt/Chờ thanh toán khi có khách vào bàn, đặt trước hoặc quá giờ 15 phút. |
| `order-updates` | `public.don_phuc_vu`, `public.chi_tiet_don` | M2 (`/service`), M4 (`/cashier`) | Đồng bộ số lượng món đang gọi và trạng thái đơn phục vụ giữa nhân viên phục vụ và thu ngân. |
| `kds-station-updates` | `public.phieu_che_bien` (hoặc hàng đợi KDS) | M3 (`/kds`), M2 (`/service`) | Đẩy phiếu gọi món mới xuống màn hình Quầy bia / Bếp nóng và báo ngược trạng thái đã ra món cho phục vụ. |
| `payment-updates` | `public.hoa_don`, `public.ca_lam_viec` | M4 (`/cashier`, `/reports`), M1 | Xác nhận giao dịch thanh toán QR/tiền mặt hoàn tất và giải phóng bàn về trạng thái `TRONG`. |

---

## 5.1. Thiết kế các cơ chế kiểm soát hệ thống (4 nhóm kiểm soát chuẩn Bài 6a)

| Nhóm kiểm soát | Cơ chế áp dụng trong thiết kế | Vị trí cài đặt cụ thể |
| :--- | :--- | :--- |
| **1. Kiểm soát truy nhập & xác thực** | Yêu cầu đăng nhập tên + mật khẩu; giải mã và kiểm tra chữ ký JWT (`HS256`/`ES256`), thời hạn `480` phút; khóa tạm `5` phút sau `5` lần nhập sai liên tiếp (`HTTP 423`); chặn tài khoản có `trang_thai = FALSE` (`HTTP 403`); phân quyền tầng API (`require_roles`) kết hợp **Row Level Security (RLS)** tầng PostgreSQL (`fn_current_user_role()`). | `backend/app/core/security.py`, `m1_tables_auth/service.py`, `supabase/migrations/001_m1_tables_auth.sql` |
| **2. Kiểm soát tính toàn vẹn dữ liệu** | Sử dụng khóa ngoại (`REFERENCES`), ràng buộc kiểm tra (`CHECK (suc_chua > 0)`, `CHECK (so_khach > 0)`) và kiểu `ENUM` đóng trong DB; tầng nghiệp vụ kiểm tra `so_khach <= suc_chua`, phát hiện trùng lịch đặt bàn trong khung `±2 giờ`, chặn `QUAN_LY` tự vô hiệu hóa chính mình, cấm xóa khu vực còn bàn hoặc xóa bàn đang phục vụ / có phiếu `CHO_DEN`. | `000_shared_enums.sql`, `001_m1_tables_auth.sql`, `m1_tables_auth/service.py` |
| **3. Kiểm soát xử lý & đồng bộ thời gian thực** | Đóng gói các thao tác chuyển trạng thái nhiều bàn (gộp bàn, thanh toán) trong hàm RPC nguyên tử `fn_m1_set_table_status` (`SECURITY DEFINER`); chuyển phiếu quá hạn 15 phút đồng thời trả bàn về `TRONG` trong một câu lệnh CTE nguyên tử tại `fn_m1_expire_overdue_reservations()`. | `001_m1_tables_auth.sql` (`fn_m1_set_table_status`, `fn_m1_expire_overdue_reservations`) |
| **4. Kiểm soát dự phòng & ghi vết (Audit)** | Mọi bảng M1 đều có `created_at` hoặc `updated_at` tự động cập nhật; phiếu đặt bàn lưu `ma_nv` để truy vết nhân viên tiếp nhận; cấu hình hai chế độ chạy (`supabase` trên Cloud và `local` SQLite dự phòng qua `SupabaseAuthProxy`) đảm bảo vẫn vận hành và kiểm thử được khi mất kết nối mạng ngoài. | `backend/app/core/config.py`, `backend/app/proxies/supabase_auth_proxy.py`, `m1_tables_auth/repository.py` |
