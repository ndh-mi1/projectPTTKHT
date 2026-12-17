## 1.5. Mô hình hóa nghiệp vụ bằng Biểu đồ hoạt động — Phân hệ 1

Nghiệp vụ đặt bàn và giữ bàn 15 phút được mô hình hóa thành 3 làn trách nhiệm: Khách hàng, Nhân viên (Phục vụ / Thu ngân) và Hệ thống. Khi nhân viên nhập thông tin đặt bàn, hệ thống kiểm tra sức chứa bàn và trùng lịch trong khung `±2 giờ`. Nếu hợp lệ, hệ thống tạo phiếu `CHO_DEN` và đổi trạng thái bàn sang `DA_DAT`. Tại thời điểm hẹn, nếu khách đến nhận bàn, nhân viên xác nhận check-in (`DA_NHAN_BAN`, bàn thành `DANG_PHUC_VU`); nếu khách hủy hoặc quá hạn `15 phút` không đến, hệ thống chuyển phiếu sang `DA_HUY` hoặc `QUA_GIO` và giải phóng bàn về `TRONG`.

![Hình: Biểu đồ hoạt động có Swimlanes — Đặt bàn và giữ bàn 15 phút (UC03)](images/fig_03_activity_uc03.png)

## 1.6. Biểu đồ Use Case, Đặc tả Use Case và SSD — Phân hệ 1

### 1.6.1. Biểu đồ Use Case Phân hệ 1

![Hình: Biểu đồ Use Case Phân hệ 1 (UC01–UC03)](images/fig_02_usecase_m1.png)

### 1.6.2. Đặc tả chi tiết các Use Case (`UC01–UC03`)

#### UC01: Đăng nhập hệ thống & Quản lý tài khoản nhân viên
- **Tác nhân:** Nhân viên (`Phục vụ`, `Bếp/Quầy bia`, `Thu ngân`, `Quản lý`), dịch vụ `Supabase Auth`.
- **Tiền điều kiện:** Tài khoản nhân viên đã tồn tại trong `nhan_vien` với `trang_thai = TRUE`.
- **Hậu điều kiện:** Nhân viên nhận được mã phiên JWT và chuyển tới màn hình làm việc đúng vai trò; quản lý có thể thêm, sửa hoặc khóa tài khoản nhân viên.
- **Luồng sự kiện chính:**
  1. Nhân viên nhập `ten_dang_nhap` và `mat_khau` tại màn hình đăng nhập.
  2. Hệ thống kiểm tra tài khoản không bị khóa quản trị (`trang_thai = TRUE`) và không trong thời gian khóa tạm.
  3. Hệ thống gửi thông tin tới `SupabaseAuthProxy` để xác thực mật khẩu.
  4. Xác thực thành công: hệ thống xóa bộ đếm lỗi, cấp `access_token` và điều hướng về trang mặc định theo vai trò (`/tables`, `/kds` hoặc `/cashier`).
- **Luồng phụ / Ngoại lệ:**
  - *Sai mật khẩu:* Tăng số lần lỗi; nếu sai 5 lần liên tiếp, khóa tạm tài khoản 5 phút (`HTTP 423`), dưới 5 lần báo `HTTP 401`.
  - *Tài khoản bị khóa:* Từ chối đăng nhập (`HTTP 403`).
  - *Quản lý nhân viên:* Chỉ `QUAN_LY` được xem danh sách, tạo tài khoản mới hoặc thay đổi vai trò/trạng thái; hệ thống chặn tự vô hiệu hóa chính mình (`HTTP 400`).

#### UC02: Quản lý Khu vực & Sơ đồ bàn
- **Tác nhân:** `Phục vụ`, `Thu ngân`, `Quản lý`.
- **Tiền điều kiện:** Nhân viên đã đăng nhập với vai trò hợp lệ.
- **Hậu điều kiện:** Trạng thái hoặc cấu hình khu vực/bàn được cập nhật trong PostgreSQL và đồng bộ qua kênh Realtime `table-status-updates`.
- **Luồng sự kiện chính:**
  1. Nhân viên mở màn hình Sơ đồ bàn, hệ thống tải danh sách khu vực (`Trong nhà`, `Sân vườn`, `Phòng VIP`) và danh sách bàn kèm thống kê trạng thái (`TRONG`, `DANG_PHUC_VU`, `DA_DAT`, `CHO_THANH_TOAN`).
  2. Nhân viên lọc theo khu vực hoặc cập nhật nhanh trạng thái của bàn được chọn.
  3. Hệ thống ghi trạng thái mới vào bảng `ban` và đẩy sự kiện đồng bộ tới các thiết bị đang mở.
- **Luồng phụ / Ngoại lệ:**
  - *Cấu hình khu vực/bàn:* Chỉ `QUAN_LY` được thêm, sửa hoặc xóa khu vực/bàn (kiểm tra `suc_chua > 0` và `so_ban` không trùng).
  - *Ràng buộc xóa:* Không cho xóa khu vực còn bàn (`HTTP 409`) và không cho xóa bàn đang `DANG_PHUC_VU`, `CHO_THANH_TOAN` hoặc đang có phiếu đặt `CHO_DEN` (`HTTP 409`).

#### UC03: Đặt bàn & Tự động giải phóng bàn quá hạn 15 phút
- **Tác nhân:** `Phục vụ`, `Thu ngân`, `Quản lý` (chính); `Khách hàng` (phụ).
- **Tiền điều kiện:** Nhân viên thuộc nhóm phục vụ/thu ngân/quản lý đã đăng nhập.
- **Hậu điều kiện:** Phiếu đặt bàn được lưu và cập nhật đúng vòng đời (`CHO_DEN` -> `DA_NHAN_BAN` / `DA_HUY` / `QUA_GIO`); trạng thái bàn tương ứng được giữ đồng bộ.
- **Luồng sự kiện chính:**
  1. Nhân viên chọn chức năng Tạo đặt bàn, chọn bàn, nhập tên khách, số điện thoại, thời gian đến và số khách.
  2. Hệ thống kiểm tra `so_khach <= suc_chua` và không trùng lịch đặt khác trên cùng bàn trong khung `±2 giờ`.
  3. Hệ thống lưu thông tin vào `khach_hang`, tạo phiếu `dat_ban` (`CHO_DEN`) và chuyển bàn sang `DA_DAT`.
  4. Khi khách tới quán, nhân viên bấm Check-in nhận bàn; phiếu chuyển sang `DA_NHAN_BAN` và bàn chuyển sang `DANG_PHUC_VU`.
- **Luồng phụ / Ngoại lệ:**
  - *Vượt sức chứa / trùng lịch:* Từ chối tạo phiếu với `HTTP 400` hoặc `HTTP 409`.
  - *Hủy đặt bàn:* Chuyển phiếu sang `DA_HUY` và trả bàn đang `DA_DAT` về `TRONG`.
  - *Quá hạn 15 phút:* Các phiếu `CHO_DEN` có `thoi_gian_den` trễ quá 15 phút được đánh dấu cảnh báo và xử lý đồng loạt chuyển `QUA_GIO`, giải phóng bàn về `TRONG`.

### 1.6.3. Biểu đồ Tuần tự mức Hệ thống (SSD) — Phân hệ 1

![Hình: Biểu đồ Tuần tự mức Hệ thống (SSD) — Phân hệ 1](images/fig_04_ssd_m1.png)

## 2.1. Quy ước mã hóa đối tượng — Phân hệ 1

| Đối tượng | Định dạng mã / định danh | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- |
| Khu vực | `ma_khu_vuc` (`UUID`), tên hiển thị (`Trong nhà`, `Sân vườn`, `Phòng VIP`) | Phân nhóm không gian phục vụ và thứ tự hiển thị tab. |
| Bàn | `ma_ban` (`UUID`), ký hiệu `so_ban` (`B01..B05`, `SV01..SV04`, `VIP01..VIP03`) | Phân biệt nhanh vị trí bàn theo khu vực cho nhân viên. |
| Nhân viên, Khách hàng, Đặt bàn | `ma_nv`, `ma_kh`, `ma_dat_ban` (`UUID`) | Định danh duy nhất toàn cục trên hệ thống và liên kết giữa các phân hệ. |

## 2.2. Mô hình ER nhánh Phân hệ 1

![Hình: Mô hình ER Peter Chen — 5 thực thể Phân hệ 1](images/fig_05_er_m1.png)

Quy tắc chuyển đổi từ mô hình ER sang mô hình quan hệ:
- 5 thực thể mạnh (`KHU_VUC`, `BAN`, `KHACH_HANG`, `DAT_BAN`, `NHAN_VIEN`) được chuyển thành 5 bảng quan hệ với khóa chính `UUID`.
- Các liên kết `1-N` chuyển thành khóa ngoại đặt tại bảng phía `N`: `ma_khu_vuc` trong `BAN`; `ma_ban`, `ma_kh`, `ma_nv` trong `DAT_BAN`.

## 3.2. Phân tích Use Case Phân hệ 1 theo 3 lớp Biên – Điều khiển – Thực thể

| Lớp kiến trúc | Thành phần trong Phân hệ 1 | Vai trò xử lý |
| :--- | :--- | :--- |
| **Biên (`<<boundary>>`)** | `LoginPage`, `TablesPage`, `ReservationsPage`, `StaffPage` | Tiếp nhận thao tác người dùng, kiểm tra đầu vào cơ bản và hiển thị kết quả/cảnh báo thời gian thực. |
| **Điều khiển (`<<control>>`)** | `M1TableAuthService` (cài đặt `ITableAuthService`) | Điều phối xác thực, khóa tài khoản 5 phút, kiểm tra sức chứa/trùng lịch ±2h và chuyển trạng thái bàn. |
| **Thực thể (`<<entity>>`) & Proxy** | `NhanVien`, `KhuVuc`, `Ban`, `KhachHang`, `DatBan`, `SupabaseM1Repository`, `SupabaseAuthProxy` | Lưu trữ dữ liệu quan hệ trong PostgreSQL và đóng gói giao tiếp xác thực Supabase Auth. |

## 3.3. Biểu đồ tuần tự và Biểu đồ giao tiếp — Phân hệ 1

![Hình: Biểu đồ Tuần tự (BCE) — Đặt bàn và kiểm soát giữ bàn 15 phút](images/fig_06_sequence_m1.png)

![Hình: Biểu đồ Giao tiếp (Communication Diagram) — UC03](images/fig_07_communication_m1.png)

## 4.1. Biểu đồ lớp thiết kế — Phân hệ 1

![Hình: Biểu đồ Lớp Thiết kế (Design Class Diagram) — Phân hệ 1](images/fig_08_design_class_m1.png)

## 4.2. Thiết kế CSDL quan hệ chuẩn 3NF — Phân hệ 1

Tất cả 5 bảng của Phân hệ 1 đều đạt chuẩn **3NF**: mọi thuộc tính không khóa phụ thuộc hàm hoàn toàn vào khóa chính `UUID` và không có phụ thuộc bắc cầu (thông tin khách đặt bàn được tách sang `khach_hang`, bảng `dat_ban` chỉ giữ khóa ngoại `ma_kh`).

### 4.2.1. Bảng Từ điển dữ liệu (8 cột chuẩn)

#### Bảng 1: `public.nhan_vien`

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_nv` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh nhân viên |
| 2 | `auth_user_id` | `UUID` | 16 B | `UNIQUE`, tham chiếu `auth.users(id)` | `NULL` | FK | Tài khoản xác thực Supabase Auth |
| 3 | `ho_ten` | `VARCHAR` | 100 | `NOT NULL`, độ dài `2..100` | — | — | Họ và tên nhân viên |
| 4 | `ten_dang_nhap` | `VARCHAR` | 50 | `NOT NULL`, `UNIQUE`, `[a-zA-Z0-9_.-]+` | — | — | Tên đăng nhập hệ thống |
| 5 | `vai_tro` | `user_role` | ENUM | `NOT NULL`, `{PHUC_VU, BEP_QUAY_BIA, THU_NGAN, QUAN_LY}` | `'PHUC_VU'` | — | Vai trò phân quyền RBAC |
| 6 | `so_dien_thoai` | `VARCHAR` | 15 | Cho phép `NULL` | `NULL` | — | Số điện thoại liên hệ |
| 7 | `trang_thai` | `BOOLEAN` | 1 B | `NOT NULL` | `TRUE` | — | Trạng thái hoạt động tài khoản |
| 8 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm tạo hồ sơ |

#### Bảng 2: `public.khu_vuc`

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_khu_vuc` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh khu vực |
| 2 | `ten_khu_vuc` | `VARCHAR` | 80 | `NOT NULL`, `UNIQUE` | — | — | Tên khu vực nhà hàng |
| 3 | `mo_ta` | `TEXT` | Biến đổi | Cho phép `NULL` | `NULL` | — | Mô tả vị trí, đặc điểm |
| 4 | `thu_tu` | `INT` | 4 B | `NOT NULL`, `>= 1` | `1` | — | Thứ tự sắp xếp hiển thị |

#### Bảng 3: `public.ban`

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_ban` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh bàn |
| 2 | `so_ban` | `VARCHAR` | 20 | `NOT NULL`, `UNIQUE` | — | — | Số hiệu bàn (`B01`, `SV01`...) |
| 3 | `suc_chua` | `INT` | 4 B | `NOT NULL`, `CHECK (suc_chua > 0)` | — | — | Số khách tối đa (`1..50`) |
| 4 | `trang_thai` | `table_status` | ENUM | `NOT NULL`, `{TRONG, DANG_PHUC_VU, DA_DAT, CHO_THANH_TOAN}` | `'TRONG'` | — | Trạng thái bàn hiện tại |
| 5 | `ma_khu_vuc` | `UUID` | 16 B | `NOT NULL`, `ON DELETE RESTRICT` | — | FK | Tham chiếu `khu_vuc(ma_khu_vuc)` |
| 6 | `ghi_chu` | `TEXT` | Biến đổi | Cho phép `NULL` | `NULL` | — | Ghi chú vị trí bàn |
| 7 | `updated_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm cập nhật gần nhất |

#### Bảng 4: `public.khach_hang`

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_kh` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã định danh khách hàng |
| 2 | `ten_kh` | `VARCHAR` | 100 | `NOT NULL`, độ dài `2..100` | — | — | Họ tên khách đặt bàn |
| 3 | `so_dien_thoai` | `VARCHAR` | 15 | `NOT NULL`, `UNIQUE`, độ dài `8..15` | — | — | Số điện thoại tra cứu khách |
| 4 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm ghi nhận khách |

#### Bảng 5: `public.dat_ban`

| STT | Tên trường | Kiểu dữ liệu | Kích thước | Ràng buộc / Miền giá trị | Giá trị mặc định | Khóa | Mô tả nghiệp vụ |
| :---: | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| 1 | `ma_dat_ban` | `UUID` | 16 B | `NOT NULL` | `gen_random_uuid()` | PK | Mã phiếu đặt bàn |
| 2 | `ma_ban` | `UUID` | 16 B | `NOT NULL`, `ON DELETE CASCADE` | — | FK | Bàn được đặt trước |
| 3 | `ma_kh` | `UUID` | 16 B | `NOT NULL`, `ON DELETE RESTRICT` | — | FK | Khách hàng đặt bàn |
| 4 | `ma_nv` | `UUID` | 16 B | `ON DELETE SET NULL` | `NULL` | FK | Nhân viên tiếp nhận đặt bàn |
| 5 | `thoi_gian_den` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | — | — | Thời gian hẹn khách đến |
| 6 | `so_khach` | `INT` | 4 B | `NOT NULL`, `CHECK (so_khach > 0)` | — | — | Số lượng khách dự kiến |
| 7 | `trang_thai` | `reservation_status` | ENUM | `NOT NULL`, `{CHO_DEN, DA_NHAN_BAN, DA_HUY, QUA_GIO}` | `'CHO_DEN'` | — | Trạng thái phiếu đặt bàn |
| 8 | `ghi_chu` | `TEXT` | Biến đổi | Cho phép `NULL` | `NULL` | — | Ghi chú yêu cầu kèm theo |
| 9 | `created_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm tạo phiếu |
| 10 | `updated_at` | `TIMESTAMPTZ` | 8 B | `NOT NULL` | `NOW()` | — | Thời điểm cập nhật trạng thái |

### 4.2.2. Chỉ mục và Hàm xử lý nghiệp vụ trong CSDL

- **Chỉ mục:** `idx_ban_khu_vuc_status` trên `ban(ma_khu_vuc, trang_thai)`; `idx_dat_ban_thoi_gian_status` trên `dat_ban(thoi_gian_den, trang_thai)`; `idx_dat_ban_ban` trên `dat_ban(ma_ban, trang_thai)`.
- **Hàm xử lý nguyên tử:** `fn_m1_set_table_status(p_ban_ids, p_status)` cập nhật trạng thái nhiều bàn cùng lúc cho nghiệp vụ mở/gộp/thanh toán bàn; `fn_m1_expire_overdue_reservations()` chuyển đồng loạt các phiếu `CHO_DEN` quá hạn 15 phút sang `QUA_GIO` và giải phóng bàn `DA_DAT` về `TRONG`.

## 4.3. Danh mục giao diện API — Phân hệ 1

| Nhóm API | Đường dẫn (`/api/v1`) | Quyền truy cập | Chức năng |
| :--- | :--- | :--- | :--- |
| Xác thực | `POST /auth/login`, `GET /auth/me` | Công khai / Đã đăng nhập | Đăng nhập cấp JWT và lấy hồ sơ phiên hiện tại |
| Nhân viên | `GET /staff`, `POST /staff`, `PATCH /staff/{staff_id}` | `QUAN_LY` | Quản lý danh sách, vai trò và khóa/mở khóa tài khoản |
| Khu vực & Bàn | `GET/POST/PATCH/DELETE /areas...`, `GET/POST/PATCH/DELETE /tables...`, `PATCH /tables/{id}/status`, `POST /tables/batch-status` | Mọi vai trò (xem), Phục vụ/Thu ngân/Quản lý (đổi trạng thái), `QUAN_LY` (CRUD) | Xem sơ đồ, cấu hình mặt bằng và cập nhật trạng thái bàn |
| Đặt bàn | `GET/POST /reservations`, `PATCH .../check-in`, `PATCH .../cancel`, `POST /reservations/expire-overdue` | `PHUC_VU`, `THU_NGAN`, `QUAN_LY` | Tạo lịch đặt, check-in nhận bàn, hủy và thu hồi bàn quá 15p |

## 5.1. Công nghệ cài đặt và dữ liệu mẫu — Phân hệ 1

Phân hệ 1 được xây dựng bằng **Next.js 16 (TypeScript)** ở Frontend, **Python FastAPI** ở Backend và lưu trữ trên **Supabase Cloud (PostgreSQL 15 + Auth + Realtime)**. Bộ dữ liệu mẫu khởi tạo gồm 5 tài khoản nhân viên thuộc 4 vai trò, 3 khu vực (`Trong nhà`, `Sân vườn`, `Phòng VIP`), 12 bàn phục vụ, 2 khách hàng và 2 phiếu đặt bàn.

## 5.2. Ảnh chụp màn hình chạy thực tế — Phân hệ 1

![Màn hình Đăng nhập hệ thống (UC01)](images/ui_01_login.png)

![Màn hình Sơ đồ bàn theo khu vực (UC02)](images/ui_02_tables.png)

![Màn hình Quản lý đặt bàn và giữ bàn 15 phút (UC03)](images/ui_03_reservations.png)

![Màn hình Quản lý nhân viên và phân quyền (UC01 — Quản lý)](images/ui_04_staff.png)

## 5.3. Kịch bản kiểm thử và kết quả chạy thử — Phân hệ 1

| STT | Kịch bản kiểm thử | Kết quả mong đợi | Kết quả thực tế |
| :---: | :--- | :--- | :---: |
| 1 | Đăng nhập đúng tài khoản, mật khẩu theo từng vai trò | Trả về JWT hợp lệ và điều hướng đúng màn hình theo vai trò | Đạt |
| 2 | Đăng nhập sai mật khẩu 5 lần liên tiếp | Từ chối và khóa tạm tài khoản 5 phút (`HTTP 423`) | Đạt |
| 3 | Nhân viên không phải Quản lý truy cập cấu hình nhân viên / khu vực | Từ chối truy cập với mã `HTTP 403` | Đạt |
| 4 | Đặt bàn vượt quá sức chứa bàn hoặc trùng khung `±2 giờ` | Hệ thống từ chối với mã `HTTP 400` / `HTTP 409` | Đạt |
| 5 | Check-in phiếu đặt bàn và xử lý phiếu quá hạn 15 phút | Check-in đổi bàn sang `DANG_PHUC_VU`; quá 15 phút đổi `QUA_GIO` và trả bàn `TRONG` | Đạt |
