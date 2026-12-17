# Hồ sơ Phân tích & Thiết kế Phân hệ M1: Quản lý Khu vực, Bàn, Đặt bàn & Tài khoản

**Học phần:** MI3120 — Phân tích và Thiết kế Hệ thống Thông tin  
**Đề tài:** Hệ thống Quản lý Phục vụ Bàn tại Nhà hàng Bia hơi (Nhóm 11)  
**Thành viên thực hiện:** Nguyễn Đình Huy — MSSV: 202418918 (Role A — Trưởng nhóm kỹ thuật & Phân hệ M1)  
**Phạm vi phân hệ:** `UC01` (Đăng nhập & Quản lý nhân viên), `UC02` (Quản lý Khu vực & Sơ đồ bàn), `UC03` (Đặt bàn & Tự động giải phóng bàn quá hạn 15 phút)

---

## Phần A: Phân tích Yêu cầu & Mô hình hóa Chức năng Phân hệ M1

### A.1. Biểu đồ Use Case cục bộ Phân hệ M1

Phân hệ M1 đóng vai trò cổng vào của toàn bộ hệ thống (cung cấp danh tính nhân viên, phân quyền theo 4 vai trò và quản lý tài nguyên nền tảng là Khu vực — Bàn — Lịch đặt bàn cho các phân hệ M2, M4).

![Hình 2: Biểu đồ Use Case Phân hệ M1 (UC01–UC03)](images/fig_02_usecase_m1.png)

### A.2. Đặc tả chi tiết các Use Case (`UC01–UC03`)

#### 1. Đặc tả `UC01`: Đăng nhập hệ thống & Quản lý tài khoản nhân viên

| Mục đặc tả | Nội dung chi tiết |
| :--- | :--- |
| **Mã & Tên Use Case** | `UC01` — Đăng nhập hệ thống & Quản lý tài khoản nhân viên |
| **Tác nhân chính / phụ** | Chính: `Nhân viên` (`Phục vụ`, `Bếp/Quầy bia`, `Thu ngân`, `Quản lý`). Phụ: `Supabase Auth` (dịch vụ xác thực). |
| **Mục tiêu** | Xác thực đúng danh tính nhân viên làm việc tại nhà hàng, cấp mã phiên JWT tương ứng với vai trò và cho phép `Quản lý` tạo, chỉnh sửa hoặc khóa tài khoản nhân viên. |
| **Tiền điều kiện** | Tài khoản nhân viên đã được khởi tạo trong bảng `nhan_vien` với `trang_thai = TRUE`; hệ thống Backend và dịch vụ xác thực đang hoạt động. |
| **Hậu điều kiện** | Nếu đăng nhập thành công: client nhận `access_token` (Bearer JWT), thông tin nhân viên và đường dẫn điều hướng mặc định theo vai trò (`redirect_to`). Nếu thêm/sửa nhân viên: dữ liệu đồng bộ giữa `auth.users` và `public.nhan_vien`. |
| **Luồng sự kiện chính (Đăng nhập)** | 1. Nhân viên mở trang `/login`, nhập `ten_dang_nhap` và `mat_khau` rồi gửi yêu cầu.<br>2. Hệ thống (`M1TableAuthService.login`) kiểm tra trường rỗng và tra cứu bản ghi `nhan_vien` theo `ten_dang_nhap`.<br>3. Hệ thống kiểm tra tài khoản có đang hoạt động (`trang_thai = TRUE`) và không trong thời gian bị khóa tạm (`locked_until`).<br>4. Hệ thống gọi `SupabaseAuthProxy.sign_in_with_password()` để đối chiếu mật khẩu.<br>5. Mật khẩu hợp lệ: reset bộ đếm `failed_login_count = 0`, ánh xạ đường dẫn điều hướng theo `vai_tro` và trả về `LoginResponse` kèm `access_token`.<br>6. Giao diện lưu phiên đăng nhập và chuyển thẳng đến màn hình công việc (`/tables`, `/kds` hoặc `/cashier`). |
| **Luồng thay thế / Ngoại lệ** | - **E1 (Sai mật khẩu):** Tăng `failed_login_count`. Nếu sai đủ `5` lần liên tiếp, đặt `locked_until = now + 5 phút` và trả về HTTP `423` (khóa tạm). Dưới 5 lần trả HTTP `401`.<br>- **E2 (Tài khoản bị khóa quản trị):** Nếu `trang_thai = FALSE`, từ chối ngay với HTTP `403`.<br>- **A1 (Quản lý nhân viên — chỉ `QUAN_LY`):** `QUAN_LY` mở `/staff`, tạo nhân viên mới (`POST /api/v1/staff`) hoặc đổi vai trò/khóa tài khoản (`PATCH /api/v1/staff/{staff_id}`). Hệ thống chặn nếu `QUAN_LY` tự vô hiệu hóa chính mình (`HTTP 400`). |
| **Yêu cầu đặc biệt** | Thời hạn phiên mặc định `480` phút (1 ca làm việc 8 tiếng); hỗ trợ cả hai thuật toán ký JWT `HS256` và `ES256`. |

#### 2. Đặc tả `UC02`: Quản lý Khu vực & Sơ đồ bàn theo thời gian thực

| Mục đặc tả | Nội dung chi tiết |
| :--- | :--- |
| **Mã & Tên Use Case** | `UC02` — Quản lý Khu vực & Sơ đồ bàn |
| **Tác nhân chính / phụ** | Chính: `Phục vụ`, `Thu ngân`, `Quản lý` (xem & cập nhật trạng thái); `Quản lý` (thêm/sửa/xóa cấu hình khu vực và bàn). |
| **Mục tiêu** | Theo dõi trực quan toàn bộ bàn theo khu vực (Trong nhà, Sân vườn, Phòng VIP), cập nhật nhanh trạng thái phục vụ và duy trì cấu hình mặt bằng quán. |
| **Tiền điều kiện** | Nhân viên đã đăng nhập với vai trò hợp lệ (`ALL_ROLES` xem được; `PHUC_VU`, `THU_NGAN`, `QUAN_LY` đổi trạng thái bàn; `QUAN_LY` cấu hình danh mục). |
| **Hậu điều kiện** | Trạng thái hoặc cấu hình khu vực/bàn được lưu trong PostgreSQL; mọi trình duyệt đang mở `/tables` nhận sự kiện qua kênh Realtime `table-status-updates`. |
| **Luồng sự kiện chính** | 1. Nhân viên mở trang `/tables`; hệ thống gọi song song `GET /api/v1/areas` và `GET /api/v1/tables`.<br>2. Hệ thống hiển thị bộ lọc khu vực, thanh thống kê nhanh theo 4 trạng thái (`TRONG`, `DANG_PHUC_VU`, `DA_DAT`, `CHO_THANH_TOAN`) và lưới thẻ bàn.<br>3. Nhân viên lọc theo khu vực hoặc chọn thao tác đổi trạng thái bàn (`PATCH /api/v1/tables/{table_id}/status`).<br>4. Hệ thống cập nhật trường `trang_thai` trong `public.ban`, kích hoạt Supabase Realtime đẩy cập nhật sang các thiết bị khác. |
| **Luồng thay thế / Ngoại lệ** | - **A1 (Cấu hình khu vực/bàn — chỉ `QUAN_LY`):** Tạo mới khu vực (`POST /api/v1/areas`) hoặc tạo mới bàn (`POST /api/v1/tables`) với kiểm tra `suc_chua` từ `1..50` và `so_ban` không trùng.<br>- **E1 (Xóa khu vực đang có bàn):** Nếu khu vực vẫn còn bàn tham chiếu, từ chối xóa với HTTP `409`.<br>- **E2 (Xóa bàn đang phục vụ):** Nếu bàn đang `DANG_PHUC_VU`, `CHO_THANH_TOAN` hoặc đang gắn phiếu đặt bàn `CHO_DEN`, từ chối xóa với HTTP `409`.<br>- **A2 (Cập nhật hàng loạt từ M2/M4):** Module M2/M4 gọi qua `ITableAuthService` hoặc `POST /api/v1/tables/batch-status` sử dụng RPC `fn_m1_set_table_status`. |
| **Yêu cầu đặc biệt** | Sức chứa `suc_chua > 0`; không tạo `so_ban` trùng lặp trong nhà hàng. |

#### 3. Đặc tả `UC03`: Đặt bàn & Tự động giải phóng bàn quá hạn 15 phút

| Mục đặc tả | Nội dung chi tiết |
| :--- | :--- |
| **Mã & Tên Use Case** | `UC03` — Tiếp nhận đặt bàn, Check-in nhận bàn & Giải phóng bàn quá hạn 15 phút |
| **Tác nhân chính / phụ** | Chính: `Phục vụ`, `Thu ngân`, `Quản lý`. Phụ: `Khách hàng` (người đặt bàn). |
| **Mục tiêu** | Ghi nhận lịch đặt bàn trước của khách, ngăn trùng bàn/quá tải chỗ ngồi, hỗ trợ nhận bàn khi khách đến hoặc thu hồi bàn trống nếu khách quá hẹn quá `15 phút`. |
| **Tiền điều kiện** | Nhân viên thuộc nhóm `FLOOR_ROLES` (`PHUC_VU`, `THU_NGAN`, `QUAN_LY`) đã đăng nhập; bàn dự kiến đặt đang tồn tại. |
| **Hậu điều kiện** | Phiếu đặt bàn được lưu ở trạng thái `CHO_DEN` và bàn chuyển `DA_DAT`; khi check-in chuyển `DA_NHAN_BAN` (bàn `DANG_PHUC_VU`); khi hủy hoặc quá hạn 15 phút trả bàn về `TRONG`. |
| **Luồng sự kiện chính** | 1. Nhân viên mở trang `/reservations`, nhấn tạo phiếu đặt bàn mới, nhập `ten_kh`, `so_dien_thoai`, chọn `ma_ban`, `thoi_gian_den` và `so_khach`.<br>2. Hệ thống (`M1TableAuthService.create_reservation`) kiểm tra bàn tồn tại và `so_khach <= ban.suc_chua`.<br>3. Hệ thống kiểm tra xung đột lịch đặt trong khoảng `±2 giờ` quanh `thoi_gian_den` đối với các phiếu đang `CHO_DEN` hoặc `DA_NHAN_BAN`.<br>4. Hệ thống upsert thông tin khách hàng vào `khach_hang` (khớp theo `so_dien_thoai`), chèn phiếu `dat_ban` (`CHO_DEN`, lưu `ma_nv` người lập) và chuyển `ban.trang_thai = DA_DAT`.<br>5. Khi khách đến quán đúng hẹn, nhân viên nhấn **Check-in nhận bàn** (`PATCH /api/v1/reservations/{id}/check-in`), hệ thống đổi phiếu sang `DA_NHAN_BAN` và đổi bàn sang `DANG_PHUC_VU`. |
| **Luồng thay thế / Ngoại lệ** | - **E1 (Vượt sức chứa):** Nếu `so_khach > suc_chua`, từ chối ngay với HTTP `400`.<br>- **E2 (Trùng khung giờ ±2 giờ hoặc bàn đang phục vụ):** Từ chối đặt bàn với HTTP `409`.<br>- **A1 (Hủy đặt bàn):** Nhân viên nhấn Hủy (`PATCH .../cancel`), hệ thống đổi phiếu sang `DA_HUY`; nếu bàn đang là `DA_DAT` thì trả về `TRONG`.<br>- **A2 (Quá hạn 15 phút):** Khi `thoi_gian_den < now - 15 phút` mà phiếu vẫn `CHO_DEN`, cờ `qua_gio_15p = TRUE` được đánh dấu nổi bật trên giao diện; khi kích hoạt xử lý (`POST /api/v1/reservations/expire-overdue` / RPC `fn_m1_expire_overdue_reservations`), các phiếu quá hạn đồng loạt chuyển sang `QUA_GIO` và bàn trả về `TRONG`. |
| **Yêu cầu đặc biệt** | Thời gian giữ bàn quá hẹn mặc định là `15` phút (`reservation_hold_minutes = 15`); cửa sổ kiểm tra trùng lịch là `±2 giờ`. |

---

### A.3. Biểu đồ Hoạt động (Activity Diagram có Swimlanes) — Luồng `UC03`

Biểu đồ chia 3 làn trách nhiệm rõ ràng giữa Khách hàng, Nhân viên (Phục vụ/Thu ngân) và Hệ thống, nhấn mạnh 3 nhánh rẽ cuối ca đặt bàn: Check-in nhận bàn, Hủy đặt bàn và Giải phóng bàn quá hạn 15 phút.

![Hình 3: Biểu đồ Hoạt động (Activity Diagram có Swimlanes) — UC03](images/fig_03_activity_uc03.png)

---

### A.4. Biểu đồ Tuần tự mức Hệ thống (SSD) cho Phân hệ M1

Sơ đồ SSD xem hệ thống như một hộp đen để làm rõ thông điệp trao đổi giữa Nhân viên với Hệ thống và dịch vụ Supabase Auth/Realtime qua 3 nhóm kịch bản `UC01`, `UC02`, `UC03`.

![Hình 4: Biểu đồ Tuần tự mức Hệ thống (SSD) — Phân hệ M1](images/fig_04_ssd_m1.png)

---

### A.5. Mô hình Thực thể – Liên kết (ER Peter Chen) — 5 Thực thể Phân hệ M1

Theo chuẩn ký hiệu **Peter Chen** (Slide Bài 4 MI3120), 5 thực thể nghiệp vụ của Phân hệ M1 (`KHU_VUC`, `BAN`, `KHACH_HANG`, `DAT_BAN`, `NHAN_VIEN`) được mô hình hóa cùng thuộc tính khóa chính gạch chân và bản số liên kết trước khi chuẩn hóa thành bảng quan hệ.

![Hình 5: Mô hình ER Peter Chen — 5 Thực thể Phân hệ M1](images/fig_05_er_m1.png)

---

## Phần B: Phân tích & Thiết kế Hướng đối tượng (OOAD — BCE)

### B.1. Biểu đồ Tuần tự Phân tích/Thiết kế (Sequence Diagram — BCE)

Sơ đồ bóc tách tương tác bên trong cho kịch bản trọng tâm `UC03` qua các lớp `<<boundary>> ReservationsPage`, `<<control>> M1TableAuthService`, `<<entity>> SupabaseM1Repository` và `PostgreSQL & Realtime`.

![Hình 6: Biểu đồ Tuần tự (BCE) — Luồng Đặt bàn & Giữ bàn 15 phút](images/fig_06_sequence_m1.png)

### B.2. Biểu đồ Giao tiếp (Communication Diagram)

Biểu đồ giao tiếp trình bày cùng kịch bản `UC03` theo góc nhìn liên kết cấu trúc giữa các đối tượng, đảm bảo quy tắc *"Relationship for every link"* (Bài 9 MI3120): mọi đường truyền thông điệp đánh số `1..8` đều tương ứng với liên kết phụ thuộc trong Biểu đồ Lớp Thiết kế.

![Hình 7: Biểu đồ Giao tiếp (Communication Diagram) — UC03](images/fig_07_communication_m1.png)

### B.3. Biểu đồ Lớp Thiết kế (Design Class Diagram)

Biểu đồ lớp thể hiện rõ:
- Giao diện hợp đồng **`<<interface>> ITableAuthService`** (`verify_tables_available`, `set_table_status`) giúp Module M2 và M4 sử dụng dịch vụ của M1 mà không phụ thuộc lớp cài đặt cụ thể.
- Lớp điều khiển **`<<control>> M1TableAuthService`** phối hợp **`<<proxy>> SupabaseAuthProxy`** và lớp kho dữ liệu **`<<entity / repository>> SupabaseM1Repository`** cùng 5 lớp thực thể miền và 3 kiểu liệt kê (`UserRole`, `TableStatus`, `ReservationStatus`).

![Hình 8: Biểu đồ Lớp Thiết kế (Design Class Diagram) — Phân hệ M1](images/fig_08_design_class_m1.png)

---

## Phần C: Thiết kế Cơ sở dữ liệu Chi tiết & Giao diện Thực tế Phân hệ M1

### C.1. Ánh xạ từ ER sang Lược đồ Quan hệ đạt chuẩn 3NF

Áp dụng 6 quy tắc chuyển đổi ER -> Quan hệ (Slide Bài 4 MI3120):
1. Mỗi thực thể mạnh (`NHAN_VIEN`, `KHU_VUC`, `BAN`, `KHACH_HANG`, `DAT_BAN`) chuyển thành một bảng quan hệ có khóa chính `UUID` (`gen_random_uuid()`).
2. Các liên kết `1-N` (`KHU_VUC — BAN`, `BAN — DAT_BAN`, `KHACH_HANG — DAT_BAN`, `NHAN_VIEN — DAT_BAN`) chuyển thành khóa ngoại (`ma_khu_vuc`, `ma_ban`, `ma_kh`, `ma_nv`) đặt tại phía `N`.
3. Kiểm tra chuẩn **3NF** (Bài 6b): mọi thuộc tính không khóa trong cả 5 bảng đều phụ thuộc hàm đầy đủ vào khóa chính đơn `UUID` (đã đạt 1NF, 2NF) và không tồn tại phụ thuộc bắc cầu giữa các thuộc tính không khóa (ví dụ thông tin tên và SĐT khách đặt bàn được tách ra bảng `khach_hang`, chỉ lưu `ma_kh` ở bảng `dat_ban`).

### C.2. Từ điển Dữ liệu (8 cột chuẩn Slide 12 Bài 6b MI3120)

#### Bảng 1: `public.nhan_vien` (Nhân viên & Tài khoản phân quyền)

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_nv` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh duy nhất của nhân viên |
| 2 | `auth_user_id` | `UUID` | 16 B | `UNIQUE`, tham chiếu `auth.users(id)` (`ON DELETE SET NULL`) | `NULL` | FK (ngoài) | Liên kết tài khoản xác thực Supabase Auth |
| 3 | `ho_ten` | `VARCHAR` | 100 | `NOT NULL`, độ dài `2..100` | — | — | Họ và tên đầy đủ của nhân viên |
| 4 | `ten_dang_nhap` | `VARCHAR` | 50 | `NOT NULL`, `UNIQUE`, mẫu `^[a-zA-Z0-9_.-]+$` | — | — | Tên tài khoản dùng khi đăng nhập |
| 5 | `vai_tro` | `user_role` | ENUM | `NOT NULL`, `{PHUC_VU, BEP_QUAY_BIA, THU_NGAN, QUAN_LY}` | `'PHUC_VU'` | — | Vai trò phân quyền RBAC trên hệ thống |
| 6 | `so_dien_thoai` | `VARCHAR` | 15 | Có thể rỗng (`NULL`) | `NULL` | — | Số điện thoại liên hệ nội bộ |
| 7 | `trang_thai` | `BOOLEAN` | 1 B | `NOT NULL` | `TRUE` | — | Trạng thái hoạt động (`TRUE`: kích hoạt, `FALSE`: khóa) |
| 8 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm tạo hồ sơ nhân viên |

#### Bảng 2: `public.khu_vuc` (Khu vực chỗ ngồi nhà hàng)

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_khu_vuc` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh duy nhất khu vực |
| 2 | `ten_khu_vuc` | `VARCHAR` | 80 | `NOT NULL`, `UNIQUE` | — | — | Tên khu vực (Trong nhà, Sân vườn, Phòng VIP...) |
| 3 | `mo_ta` | `TEXT` | Biến đổi | Không bắt buộc | `NULL` | — | Mô tả vị trí, đặc điểm khu vực |
| 4 | `thu_tu` | `INT` | 4 B | `NOT NULL`, `>= 1` | `1` | — | Thứ tự ưu tiên hiển thị tab trên sơ đồ bàn |

#### Bảng 3: `public.ban` (Danh sách bàn phục vụ)

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_ban` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh duy nhất của bàn |
| 2 | `so_ban` | `VARCHAR` | 20 | `NOT NULL`, `UNIQUE` | — | — | Ký hiệu bàn hiển thị cho nhân viên (ví dụ `B01`, `SV02`, `VIP01`) |
| 3 | `suc_chua` | `INT` | 4 B | `NOT NULL`, `CHECK (suc_chua > 0)` | — | — | Số khách tối đa của bàn (`1..50`) |
| 4 | `trang_thai` | `table_status` | ENUM | `NOT NULL`, `{TRONG, DANG_PHUC_VU, DA_DAT, CHO_THANH_TOAN}` | `'TRONG'` | — | Trạng thái phục vụ hiện tại của bàn |
| 5 | `ma_khu_vuc` | `UUID` | 16 B | `NOT NULL`, `ON DELETE RESTRICT` | — | FK | Tham chiếu `public.khu_vuc(ma_khu_vuc)` |
| 6 | `ghi_chu` | `TEXT` | Biến đổi | Không bắt buộc | `NULL` | — | Ghi chú vị trí (gần quạt, ngoài hiên...) |
| 7 | `updated_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Mốc thời gian cập nhật trạng thái bàn gần nhất |

#### Bảng 4: `public.khach_hang` (Khách hàng đặt bàn)

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_kh` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh khách hàng |
| 2 | `ten_kh` | `VARCHAR` | 100 | `NOT NULL`, độ dài `2..100` | — | — | Tên khách hàng liên hệ đặt bàn |
| 3 | `so_dien_thoai` | `VARCHAR` | 15 | `NOT NULL`, `UNIQUE`, độ dài `8..15` | — | — | Số điện thoại duy nhất để tra cứu khách quen khi upsert |
| 4 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm lưu khách hàng lần đầu |

#### Bảng 5: `public.dat_ban` (Phiếu đặt bàn trước)

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_dat_ban` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh phiếu đặt bàn |
| 2 | `ma_ban` | `UUID` | 16 B | `NOT NULL`, `ON DELETE CASCADE` | — | FK | Bàn được đặt trước, tham chiếu `public.ban(ma_ban)` |
| 3 | `ma_kh` | `UUID` | 16 B | `NOT NULL`, `ON DELETE RESTRICT` | — | FK | Khách đặt bàn, tham chiếu `public.khach_hang(ma_kh)` |
| 4 | `ma_nv` | `UUID` | 16 B | `ON DELETE SET NULL` | `NULL` | FK | Nhân viên tiếp nhận đặt bàn, tham chiếu `public.nhan_vien(ma_nv)` |
| 5 | `thoi_gian_den` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | — | — | Thời gian hẹn khách tới quán |
| 6 | `so_khach` | `INT` | 4 B | `NOT NULL`, `CHECK (so_khach > 0)` | — | — | Số lượng khách dự kiến của đoàn |
| 7 | `trang_thai` | `reservation_status` | ENUM | `NOT NULL`, `{CHO_DEN, DA_NHAN_BAN, DA_HUY, QUA_GIO}` | `'CHO_DEN'` | — | Vòng đời phiếu đặt bàn |
| 8 | `ghi_chu` | `TEXT` | Biến đổi | Không bắt buộc | `NULL` | — | Yêu cầu kèm theo (bàn gần quầy bia, đặt mồi trước...) |
| 9 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm tạo phiếu |
| 10 | `updated_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm cập nhật trạng thái phiếu (check-in / hủy / quá giờ) |

### C.3. Chỉ mục (Index) và Ràng buộc Toàn vẹn Động / Hàm RPC

1. **Chỉ mục tăng tốc truy vấn (`001_m1_tables_auth.sql`):**
   - `idx_ban_khu_vuc_status ON public.ban(ma_khu_vuc, trang_thai)`: Tối ưu truy vấn lọc sơ đồ bàn theo khu vực và trạng thái bàn trống.
   - `idx_dat_ban_thoi_gian_status ON public.dat_ban(thoi_gian_den, trang_thai)`: Tăng tốc truy vấn tìm phiếu `CHO_DEN` quá hạn 15 phút và danh sách đặt bàn theo khung giờ.
   - `idx_dat_ban_ban ON public.dat_ban(ma_ban, trang_thai)`: Tăng tốc kiểm tra trùng lịch đặt theo từng bàn.

2. **Hàm RPC & Kiểm soát toàn vẹn động (`SECURITY DEFINER`):**
   - `public.fn_m1_set_table_status(p_ban_ids UUID[], p_status table_status)`: Kiểm tra rỗng và đảm bảo mọi ID bàn đều hợp lệ trước khi cập nhật trạng thái đồng loạt trong cùng một giao dịch.
   - `public.fn_m1_expire_overdue_reservations()`: Sử dụng CTE cập nhật nguyên tử đồng thời chuyển các phiếu `dat_ban` thỏa mãn `trang_thai = 'CHO_DEN' AND thoi_gian_den < NOW() - INTERVAL '15 minutes'` sang `QUA_GIO` và giải phóng các bàn đang ở trạng thái `DA_DAT` về `TRONG`.
   - `public.fn_current_user_role()`: Đọc vai trò từ `nhan_vien` ứng với `auth.uid()` đang hoạt động để thực thi 9 chính sách **Row Level Security (RLS)** trên 5 bảng M1.

### C.4. Thiết kế Giao diện Thực tế Phân hệ M1 (kèm ảnh chạy kiểm chứng)

1. **Màn hình Đăng nhập (`/login`):** Form nhập `ten_dang_nhap` và `mat_khau`, thông báo rõ lỗi khóa tạm 5 phút hoặc sai mật khẩu, kèm phần chọn nhanh tài khoản demo theo vai trò khi kiểm thử.

![Giao diện Đăng nhập hệ thống M1](images/ui_01_login.png)

2. **Màn hình Sơ đồ Bàn (`/tables`):** Hiển thị bộ đếm nhanh 4 trạng thái bàn, tab lọc khu vực (`Trong nhà`, `Sân vườn`, `Phòng VIP`), lưới thẻ bàn với nút chuyển trạng thái trực tiếp, chỉ báo kết nối Realtime `table-status-updates` và form thêm khu vực/bàn dành cho `QUAN_LY`.

![Giao diện Sơ đồ Bàn M1](images/ui_02_tables.png)

3. **Màn hình Đặt bàn (`/reservations`):** Cho phép tạo phiếu đặt trước (kiểm tra sức chứa & trùng lịch ±2h), nút **Check-in nhận bàn**, **Hủy lịch** và nút **Xử lý quá hạn 15 phút** đánh dấu nổi bật các phiếu quá giờ.

![Giao diện Đặt bàn M1](images/ui_03_reservations.png)

4. **Màn hình Quản lý Nhân viên (`/staff` — chỉ `QUAN_LY`):** Bảng danh sách tài khoản theo 4 vai trò RBAC, tạo tài khoản đồng bộ Supabase Auth và bật/tắt trạng thái khóa tài khoản (chặn tự khóa chính mình).

![Giao diện Quản lý Nhân viên M1](images/ui_04_staff.png)

### C.5. Danh mục API Router Phân hệ M1 (`/api/v1`)

| Nhóm chức năng | Phương thức & Đường dẫn | Quyền truy cập | Chức năng chính |
| :--- | :--- | :--- | :--- |
| **Hệ thống** | `GET /tables/health`, `/reservations/health`, `/staff/health` | Công khai / `QUAN_LY` (staff) | Kiểm tra trạng thái sẵn sàng và phân quyền M1 |
| **Xác thực** | `POST /auth/login`, `GET /auth/me` | Công khai (`login`) / Đã đăng nhập (`me`) | Đăng nhập tên+mật khẩu, cấp JWT, đọc hồ sơ hiện tại |
| **Nhân viên** | `GET /staff`, `POST /staff`, `PATCH /staff/{staff_id}` | `QUAN_LY` | Quản lý danh sách nhân viên, vai trò và khóa/mở khóa |
| **Khu vực** | `GET /areas`, `POST /areas`, `PATCH/DELETE /areas/{area_id}` | `ALL_ROLES` (xem) / `QUAN_LY` (CRUD) | Xem thống kê khu vực và cấu hình khu vực |
| **Bàn** | `GET /tables`, `POST/PATCH/DELETE /tables...`, `PATCH /tables/{id}/status`, `POST /tables/batch-status` | `ALL_ROLES` (xem), `FLOOR_ROLES` (status), `QUAN_LY` (CRUD) | Lọc sơ đồ bàn, đổi trạng thái đơn lẻ hoặc hàng loạt |
| **Đặt bàn** | `GET/POST /reservations`, `PATCH .../check-in`, `PATCH .../cancel`, `POST /reservations/expire-overdue` | `FLOOR_ROLES` (`PHUC_VU`, `THU_NGAN`, `QUAN_LY`) | Đặt bàn, check-in nhận bàn, hủy và giải phóng bàn quá 15p |

---

## Phần D: Kế hoạch Kiểm thử, Kết quả Chạy thực tế & Tự đánh giá

### D.1. Chiến lược và kết quả kiểm chứng Phân hệ M1

Toàn bộ Phân hệ M1 đã được triển khai, nạp dữ liệu thật lên Supabase Cloud (`000_shared_enums.sql` + `001_m1_tables_auth.sql` với 5 tài khoản nhân viên, 3 khu vực, 12 bàn, 2 khách hàng, 2 phiếu đặt bàn) và kiểm chứng tự động qua cả Backend lẫn Frontend:

| Hạng mục kiểm chứng | Lệnh thực thi | Kết quả quan sát |
| :--- | :--- | :--- |
| **Kiểm thử Backend API & Nghiệp vụ M1** | `pytest -v` (`test_stage1_scaffold.py` + `test_m1_tables_auth.py`) | **7 passed in 2.49s** (kiểm tra login sai 5 lần khóa 423, chặn tự khóa quản lý, RBAC 403, tạo/lọc bàn, đặt bàn vượt sức chứa 400, trùng khung ±2h 409, check-in và tự động hết hạn 15 phút). |
| **Biên dịch & Kiểm tra tĩnh Frontend** | `npm run build` và `npm run lint` | Mã thoát **0**, build thành công **13 route tĩnh**, không lỗi ESLint/TypeScript. |
| **Kiểm tra hiển thị trình duyệt thật** | Chụp kiểm tra tại `1440px` (4 màn hình M1) và `390px` (mobile) | Tràn ngang (`overflow`): **OK**, lỗi runtime console/page: **0**. |

### D.2. Tự đánh giá phạm vi Role A

1. **Mức độ hoàn thành:** Đạt 100% các đầu việc giai đoạn Thiết kế khung, Cài đặt Database/Backend/Frontend M1 và Bộ hồ sơ PTTK phần Role A (gồm kiến trúc dùng chung, quy trình RUP, FURPS+, 4 kiểm soát an toàn, đặc tả UC01–UC03, 8 sơ đồ Draw.io chuẩn ký hiệu UML & Peter Chen, từ điển dữ liệu 8 cột chuẩn 3NF và ảnh chạy thực tế).
2. **Điểm mạnh:** Phân hệ M1 tách biệt sạch sẽ qua `ITableAuthService`, đảm bảo các thành viên M2/M3/M4 tích hợp song song mà không phải sửa trực tiếp vào bảng hay mã nguồn của nhau.
3. **Điểm cần phối hợp tiếp cùng nhóm:** Khi toàn bộ 4 thành viên hợp nhất nhánh về `main`, cần chạy kịch bản kiểm thử liên thông end-to-end đầy đủ (`M1 đặt bàn -> M2 gọi món -> M3 KDS -> M4 thanh toán trả bàn`) trên dữ liệu thực Supabase để hoàn thiện phần kiểm thử tổng hợp cuối cùng của Nhóm 11.
