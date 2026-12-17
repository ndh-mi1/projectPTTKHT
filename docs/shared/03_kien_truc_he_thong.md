## 3.1. Phân tích kiến trúc tổng thể

Hệ thống áp dụng kiến trúc **Web Client–Server phân tầng 3 lớp** kết hợp phong cách **Modular Monolith** ở tầng nghiệp vụ:

1. **Tầng Trình diễn (Next.js 16 App Router):** Hiển thị giao diện làm việc theo từng vai trò thông qua khung điều hướng dùng chung (`AppShell`), gọi API bằng `apiClient.ts` (đính kèm Bearer JWT) và nhận sự kiện thay đổi dữ liệu tức thì qua `supabase.ts`.
2. **Tầng Nghiệp vụ (Python FastAPI):** Tập trung toàn bộ 4 phân hệ (`m1_tables_auth`, `m2_orders_service`, `m3_menu_kds`, `m4_billing_reports`) dưới tiền tố `/api/v1`, dùng chung tầng `core/` (cấu hình, giải mã JWT `HS256`/`ES256`, kiểm tra vai trò `require_roles`), tầng `contracts/` và tầng `proxies/`.
3. **Tầng Dữ liệu & Đồng bộ (Supabase PostgreSQL 15):** Lưu trữ tập trung 14 bảng dữ liệu dùng chung 7 kiểu `ENUM` (`000_shared_enums.sql`), áp dụng phân quyền mức dòng (**Row Level Security**) và dịch vụ **Supabase Auth / Realtime**.

## 4.1. Thiết kế kiến trúc gói và giao diện giữa các module

![Hình: Kiến trúc phân tầng và sơ đồ gói hệ thống](../m1_tables_auth/images/fig_01_architecture.png)

Để tránh phụ thuộc vòng (DAG) và giúp 4 phân hệ phát triển độc lập không xung đột:
- Gói `contracts/` định nghĩa sẵn 4 giao diện giao tiếp (`ITableAuthService`, `IOrderService`, `IMenuKdsService`, `IBillingReportService`). Các module nghiệp vụ chỉ gọi chéo thông qua interface, không truy cập trực tiếp mã nội bộ hay bảng dữ liệu của module khác.
- Giao tiếp với dịch vụ xác thực bên ngoài được tách riêng qua lớp **`<<subsystem proxy>> SupabaseAuthProxy`**, cô lập phần xử lý nghiệp vụ khỏi giao thức chi tiết của dịch vụ xác thực.

## 4.3. Thiết kế giao thức giao tiếp và các kiểm soát hệ thống

### 4.3.1. Giao thức REST API và các kênh đồng bộ thời gian thực

- **Chuẩn REST API (`/api/v1/*`):** Giao tiếp dữ liệu định dạng `application/json`, kiểm tra hợp lệ bằng Pydantic v2, xác thực qua header `Authorization: Bearer <token>`. Các lỗi nghiệp vụ được chuẩn hóa rõ theo mã HTTP (`400` sai dữ liệu, `401` chưa đăng nhập, `403` sai vai trò hoặc bị khóa, `404` không tìm thấy, `409` xung đột trạng thái bàn/lịch đặt, `423` khóa tạm đăng nhập).
- **Bốn kênh đồng bộ Supabase Realtime:**

| Tên kênh | Bảng theo dõi | Mục đích đồng bộ |
| :--- | :--- | :--- |
| `table-status-updates` | `ban`, `dat_ban` | Cập nhật tức thì trạng thái Trống, Đang phục vụ, Đã đặt, Chờ thanh toán trên sơ đồ bàn. |
| `order-updates` | `don_phuc_vu`, `chi_tiet_don` | Đồng bộ danh sách món đã gọi giữa phục vụ và thu ngân. |
| `kds-station-updates` | `phieu_che_bien` | Đẩy phiếu gọi món mới xuống Bếp nóng / Quầy bia và báo ra món. |
| `payment-updates` | `hoa_don`, `ca_lam_viec` | Đồng bộ hoàn tất thanh toán và giải phóng bàn về trống. |

### 4.3.2. Thiết kế 4 nhóm kiểm soát hệ thống

| Nhóm kiểm soát | Biện pháp thiết kế áp dụng |
| :--- | :--- |
| **1. Kiểm soát truy nhập** | Xác thực JWT (thời hạn phiên 480 phút), kiểm tra vai trò qua `require_roles` ở Backend kết hợp Row Level Security (`fn_current_user_role()`) tại PostgreSQL; tự động khóa tạm 5 phút sau 5 lần sai mật khẩu. |
| **2. Kiểm soát toàn vẹn dữ liệu** | Ràng buộc khóa ngoại, `CHECK` giá trị dương (`suc_chua > 0`, `so_khach > 0`), kiểu `ENUM` cố định; kiểm tra sức chứa bàn, chống trùng lịch `±2 giờ`, chặn xóa bàn đang phục vụ và cấm quản lý tự khóa tài khoản của mình. |
| **3. Kiểm soát xử lý đồng thời** | Thực thi cập nhật trạng thái nhiều bàn và thu hồi bàn quá hạn 15 phút trong các hàm xử lý nguyên tử tại CSDL (`fn_m1_set_table_status`, `fn_m1_expire_overdue_reservations`). |
| **4. Kiểm soát ghi vết & dự phòng** | Lưu đầy đủ dấu thời gian `created_at`/`updated_at` và mã nhân viên thực hiện `ma_nv`; hỗ trợ cấu hình CSDL cục bộ dự phòng (`LocalSQLite`) phục vụ kiểm thử độc lập khi mất kết nối mạng. |
