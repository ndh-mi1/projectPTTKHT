# HỒ SƠ PHÂN TÍCH & THIẾT KẾ HỆ THỐNG — PHÂN HỆ 3 (GÓI C)
**Quản lý Thực đơn & Điều phối Bếp nóng / Quầy rót bia (KDS)**

- **Thành viên phụ trách:** Nguyễn Hoàng Long — MSSV: `202418938` (Nhóm 11 — MI3120, ĐHBK Hà Nội)
- **Phạm vi:** Chức năng `3.1` → `3.4`; 3 bảng Single-Writer (`danh_muc_mon`, `mon_an`, `phieu_che_bien`); API `/api/v1/menu/*`, `/api/v1/kds/*`; hợp đồng `IMenuKdsService`; màn hình `/menu`, `/kds`.
- **Sơ đồ đi kèm:**
  - Nguồn Draw.io 4 tab chỉnh sửa được: `docs/m3_menu_kds/M3_Sodo_PTTK.drawio`
  - Ảnh PNG minh họa: `docs/m3_menu_kds/diagrams/UC_M3.png`, `Activity_KDS_Swimlane.png`, `Sequence_KDS_HetMon.png`, `Class_State_M3.png`

---

## CHƯƠNG 1: ĐẶC TẢ YÊU CẦU & USE CASE PHÂN HỆ 3 (Bài 2, 7, A1, A2)

### 1.1. Mô hình hóa Quy trình Điều phối KDS & Kiểm soát Hết món (Activity Swimlanes)
*(Chi tiết biểu đồ phân làn 4 actor `Phục vụ — Hệ thống M3 — Quầy rót bia — Bếp nóng` tại `Activity_KDS_Swimlane.png`)*:
1. **Nhận đợt gọi món & Phân tách tự động (`IMenuKdsService.dispatch_order_items`):** Hệ thống kiểm tra `ma_chi_tiet` idempotent, xác thực `con_mon = TRUE` và trừ tồn `so_luong_con_lai` (nếu có), sau đó **Fork** tách song song phiếu theo `danh_muc_mon.tram_che_bien`:
   - Nhánh **`QUAY_BIA` (Độc lập & Tốc độ cao):** Hỗ trợ thao tác **1 chạm** `CHO_CHE_BIEN → DA_RA_MON` (hoặc qua `DANG_LAM`), xuất sản lượng ngay để chốt bill cuối bữa.
   - Nhánh **`BEP_NONG` (Bếp nấu theo ghi chú):** Hiển thị nổi bật ghi chú (*ít cay, không hành*), đi đúng 2 bước `CHO_CHE_BIEN → DANG_LAM → DA_RA_MON`.
2. **Xử lý tình huống Hết món (`QT2`):** Khi Quầy bia hoặc Bếp nóng bấm **Báo hết món (`HET_MON`)**:
   - Trigger & Service tự động cập nhật `mon_an.con_mon = FALSE` toàn hệ thống → màn hình gọi món (M2) khóa không cho gọi thêm.
   - Các phiếu `CHO_CHE_BIEN` của bàn khác đã gọi từ trước **không tự hủy**, được giữ nguyên kèm cờ cảnh báo `mon_da_het = TRUE` để Bếp chủ động kiểm tra nguyên liệu làm nốt hoặc báo hết từng phiếu.

### 1.2. Đặc tả Chi tiết 4 Use Case Chính (Đúng 9 Mục Chuẩn Slide 13 Bài 7)

#### UC-M3-01: Quản lý danh mục & thực đơn (`3.1`)
1. **Tên:** Quản lý danh mục & thực đơn (`UC-M3-01`).
2. **Mô tả ngắn gọn:** Cho phép Quản lý thêm, sửa, tìm kiếm, phân trạm chế biến (`QUAY_BIA` / `BEP_NONG`) và xóa danh mục/món ăn hợp lệ.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Quản lý mở màn hình `/menu`, chọn `Thêm danh mục` hoặc `Thêm món mới` / `Sửa`.
     2. Nhập mã món (`M-BIA01`), tên món, danh mục, ĐVT, đơn giá (`> 0đ`), số lượng giới hạn ca (để trống = gạt tay).
     3. Hệ thống kiểm tra hợp lệ (`don_gia > 0`, mã món không trùng, danh mục tồn tại) và lưu vào CSDL.
     4. Hệ thống trả về bản ghi mới và cập nhật giao diện `/menu`.
   - **Luồng phụ / Ngoại lệ:**
     - *E1 (Đơn giá `<= 0` hoặc tên trắng):* Hệ thống chặn `422 Unprocessable Entity` (không cho phép món `0đ` tránh spam/lạm dụng order).
     - *E2 (Trùng mã món hoặc xóa danh mục đang còn món):* Chặn `409 Conflict` (`ON DELETE RESTRICT`).
     - *E3 (Không phải Quản lý):* Nhân viên Phục vụ/Bếp gọi API sửa giá bị chặn `403 Forbidden`.
4. **Các quan hệ:** Khởi phát bởi `Quản lý`; `«include»` `Đăng nhập hệ thống` (`UC-M1-01`).
5. **Các biểu đồ hoạt động:** Xem Tab 2 — `M3_Sodo_PTTK.drawio`.
6. **Các yêu cầu đặc biệt:** Giá mới chỉ áp dụng cho các lượt gọi sau (bảo toàn **QT3** trên đơn cũ).
7. **Tiền điều kiện:** Người dùng đã đăng nhập với vai trò `QUAN_LY`.
8. **Hậu điều kiện:** Danh mục/món ăn được lưu đúng trạm chế biến và sẵn sàng cho màn hình gọi món (M2).
9. **Các biểu đồ khác:** `UC_M3.png`, `Class_State_M3.png`.

#### UC-M3-02: Cập nhật tình trạng món & tồn kho tùy chọn (`3.2`)
1. **Tên:** Cập nhật tình trạng món Còn món / Hết món (`UC-M3-02`).
2. **Mô tả ngắn gọn:** Cho phép Bếp/Quầy bia hoặc Quản lý gạt trạng thái `Còn món / Hết món` tức thời hoặc điều chỉnh `so_luong_con_lai` cho món giới hạn suất.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Tác nhân tìm món trên `/menu` và bấm nút gạt **Báo hết** / **Mở bán** (hoặc nhập `so_luong_con_lai`).
     2. Hệ thống gửi `PATCH /api/v1/menu/items/{ma_mon}/availability`.
     3. Hệ thống cập nhật `mon_an.con_mon` (và `so_luong_con_lai` nếu có), phát sự kiện Supabase Realtime.
     4. Màn hình gọi món (M2) nhận trạng thái mới và khóa/mở quyền chọn món theo **QT2**.
   - **Luồng phụ / Ngoại lệ:**
     - *E1 (Bật `Còn món` khi `so_luong_con_lai = 0`):* Hệ thống chặn `409 Conflict`, yêu cầu nhập số lượng `> 0` hoặc bỏ giới hạn tồn.
     - *A1 (Mở bán lại món từng `HET_MON`):* Không tự hồi sinh các phiếu cũ đã đóng/hết món.
4. **Các quan hệ:** Khởi phát bởi `Nhân viên Bếp / Quầy bia` hoặc `Quản lý`; `«extend»` từ `UC-M3-04` khi báo hết món trên phiếu KDS.
5. **Các biểu đồ hoạt động:** Xem `Activity_KDS_Swimlane.png`.
6. **Các yêu cầu đặc biệt:** Bếp/Quầy bia chỉ được gọi `/availability`, tuyệt đối không sửa được `don_gia` (`403`).
7. **Tiền điều kiện:** Đã đăng nhập vai trò `BEP_QUAY_BIA` hoặc `QUAN_LY`; món ăn tồn tại.
8. **Hậu điều kiện:** `mon_an.con_mon` được cập nhật tức thời trên toàn hệ thống.
9. **Các biểu đồ khác:** `Sequence_KDS_HetMon.png`.

#### UC-M3-03: Điều phối Quầy rót bia — Luồng nhanh 1 chạm (`3.3`)
1. **Tên:** Điều phối Quầy rót bia (`UC-M3-03`).
2. **Mô tả ngắn gọn:** Hiển thị riêng các phiếu bia/đồ uống (`QUAY_BIA`) và cho phép nhân viên Quầy bia chốt ra món chỉ với 1 lần chạm.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Hệ thống nhận đợt gọi từ M2 và đẩy phiếu `QUAY_BIA` lên cột Quầy rót bia của `/kds`.
     2. Nhân viên Quầy bia xem số bàn, đợt gọi, số lượng và ghi chú (*ít bọt, không đá*).
     3. Nhân viên bấm **Ra món ngay (1 chạm)** (`CHO_CHE_BIEN → DA_RA_MON`) hoặc **Đang rót** (`DANG_LAM → DA_RA_MON`).
     4. Hệ thống cập nhật `phieu_che_bien`, lưu `nguoi_xu_ly` và đồng bộ `chi_tiet_order.trang_thai = DA_RA_MON` sang M2.
   - **Luồng phụ / Ngoại lệ:**
     - *E1 (Chuyển ngược từ `DA_RA_MON` về `DANG_LAM`):* Chặn `409 Conflict`.
4. **Các quan hệ:** Tác nhân chính `Nhân viên Bếp / Quầy bia`; tương tác hệ thống M2 (`chi_tiet_order`).
5. **Các biểu đồ hoạt động:** `Activity_KDS_Swimlane.png`.
6. **Các yêu cầu đặc biệt:** Giao diện tối ưu giờ cao điểm, nút chạm lớn `>= 38px`, cập nhật Realtime + fallback polling `8s`.
7. **Tiền điều kiện:** Có phiếu KDS thuộc trạm `QUAY_BIA` ở trạng thái `CHO_CHE_BIEN` hoặc `DANG_LAM`.
8. **Hậu điều kiện:** Phiếu chuyển `DA_RA_MON`, ghi nhận sản lượng bia cho hóa đơn cuối bữa.
9. **Các biểu đồ khác:** `Class_State_M3.png`.

#### UC-M3-04: Điều phối Bếp nóng & Báo hết món (`3.4`)
1. **Tên:** Điều phối Bếp nóng & Báo hết món (`UC-M3-04`).
2. **Mô tả ngắn gọn:** Nhân viên Bếp nhận phiếu món ăn + ghi chú chế biến, cập nhật tuần tự `Đang làm → Đã ra món` hoặc báo `Hết món` theo QT2.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Bếp nóng xem danh sách phiếu chờ trên cột `BEP_NONG` (sắp theo thời gian chờ tăng dần).
     2. Bếp bấm **Nhận nấu** (`CHO_CHE_BIEN → DANG_LAM`).
     3. Khi nấu xong, bếp bấm **Đã ra món** (`DANG_LAM → DA_RA_MON`); hệ thống đồng bộ M2.
   - **Luồng phụ / Ngoại lệ:**
     - *A1 (Báo hết món `HET_MON` — QT2):* Từ `CHO_CHE_BIEN` hoặc `DANG_LAM`, bếp bấm **Báo hết món** → khóa `mon_an.con_mon = FALSE`, các phiếu `CHO_CHE_BIEN` cũ gắn cờ cảnh báo `mon_da_het = TRUE`.
     - *E1 (Nhảy cóc `CHO_CHE_BIEN → DA_RA_MON` trên `BEP_NONG`):* Chặn `409 Conflict` vì bếp nóng bắt buộc xác nhận `DANG_LAM` để Phục vụ không tự hủy nhầm món đang nấu.
4. **Các quan hệ:** Tác nhân chính `Nhân viên Bếp / Quầy bia`; `«extend»` tới `UC-M3-02` khi chuyển `HET_MON`.
5. **Các biểu đồ hoạt động:** `Activity_KDS_Swimlane.png`.
6. **Các yêu cầu đặc biệt:** Bắt buộc kiểm tra chuyển trạng thái hợp lệ ở tầng Service (`_STATION_TRANSITIONS`).
7. **Tiền điều kiện:** Phiếu thuộc trạm `BEP_NONG` chưa kết thúc (`CHO_CHE_BIEN` / `DANG_LAM`).
8. **Hậu điều kiện:** Tiến độ chế biến được cập nhật chính xác trên KDS và màn hình Phục vụ (M2).
9. **Các biểu đồ khác:** `Sequence_KDS_HetMon.png`, `Class_State_M3.png`.

### 1.3. Yêu cầu Phi chức năng Phân hệ 3 (Chuẩn FURPS+ — Slide 18 Bài 7)
- **Functionality:** RBAC 4 vai trò tách bạch (`QUAN_LY` CRUD giá/món; `BEP_QUAY_BIA` vận hành KDS & toggle còn/hết; `PHUC_VU` chỉ hủy phiếu `CHO_CHE_BIEN`); RLS bật trên cả 3 bảng.
- **Usability:** Tách 2 cột Quầy bia / Bếp nóng trực quan; ghi chú bếp tô màu hổ phách nổi bật; đồng hồ đếm phút chờ.
- **Reliability:** Idempotent dispatch qua `ma_chi_tiet UNIQUE` chống rót trùng; Trigger QT2 bảo vệ kép tại DB.
- **Performance:** Index kép `(tram_che_bien, trang_thai, thoi_gian_tao)` giúp truy vấn hàng đợi KDS < 100ms; Realtime Supabase + polling 8s.
- **Supportability:** Giao tiếp M2 qua Protocol `IMenuKdsService` + `IMenuKdsRepository` tách rời khỏi SQLite/PostgreSQL.

---

## CHƯƠNG 2: MÃ HÓA & ER 3 MỨC PHÂN HỆ 3 (Bài 4)

- **Mã hóa (`ma_mon_code`):** `M-BIA01..04` (Bia hơi/chai), `M-DU01..03` (Đồ uống khác), `M-NN01..04` (Đồ nhắm nhanh), `M-BC01..04` (Món nướng/xào/lẩu).
- **Biến đổi ER nhánh M3:**
  - *ER Mở rộng → Kinh điển:* Thuộc tính phân trạm `Quầy bia / Bếp nóng` chuẩn hóa thành thực thể `danh_muc_mon` (`1–N` với `mon_an`) để không lặp tên trạm trên từng món.
  - *ER Kinh điển → Hạn chế (Quy tắc 5):* Liên kết `1–1` giữa `chi_tiet_order` và `phieu_che_bien` biểu diễn qua khóa ngoại `ma_chi_tiet UNIQUE`.

---

## CHƯƠNG 3: PHÂN TÍCH & THIẾT KẾ HƯỚNG ĐỐI TƯỢNG OOAD (Bài 8, 9, 10)

### 3.1. Mô hình 3 Lớp BCE (`Lesson9`)
- **`<<boundary>>`:** `ManHinhThucDon` (`/menu`), `ManHinhKDS` (`/kds`), `IMenuKdsService` (cửa tiếp nhận từ M2).
- **`<<control>>`:** `M3MenuKdsService` (điều phối nghiệp vụ thực đơn, kiểm tra tồn, kiểm tra FSM KDS theo trạm, đồng bộ M2).
- **`<<entity>>`:** `DanhMucMon`, `MonAn`, `PhieuCheBien`.
- **Tuân thủ nguyên tắc BCE:** Actor chỉ giao tiếp `<<boundary>>`, `<<boundary>>` gọi `M3MenuKdsService`, `M3MenuKdsService` truy xuất `IMenuKdsRepository` (`LocalSQLiteM3Repository` / `SupabaseM3Repository`).

### 3.2. Định lượng Cơ chế Phân tích (`Lesson9` Slide 35)
- **Danh mục & Món ăn (`danh_muc_mon`, `mon_an`):** ~50–150 món, dung lượng < 100 KB, đọc thường xuyên (cache/index theo `ma_danh_muc, con_mon`).
- **Phiếu chế biến (`phieu_che_bien`):** ~1.500–3.000 dòng/ngày, truy vấn liên tục mỗi 8 giây hoặc qua Realtime stream; có index `(tram_che_bien, trang_thai, thoi_gian_tao)` để không quét toàn bảng khi bàn đông.

*(Chi tiết Sequence & Communication Diagram + Class Diagram + Statechart xem trong `Sequence_KDS_HetMon.png` và `Class_State_M3.png`.)*

---

## CHƯƠNG 4: THIẾT KẾ CSDL 3NF, TỪ ĐIỂN DỮ LIỆU 8 CỘT & REST API (Bài 6a, 6b)

### 4.1. Chuẩn hóa 3NF & Phi chuẩn có chủ đích
- `danh_muc_mon` (`ma_danh_muc`) và `mon_an` (`ma_mon`) đạt **3NF thuần** (không có phụ thuộc bắc cầu: `tram_che_bien` chỉ nằm ở `danh_muc_mon`).
- `phieu_che_bien` (`ma_phieu`) giữ `so_ban` và `tram_che_bien` theo cơ chế **phi chuẩn hóa có chủ đích** (Slide 13 Bài 6b) để đọc KDS 1 bước và giữ nguyên lịch sử trạm đã chế biến dù danh mục món đổi sau đó.

### 4.2. Bảng Từ điển Dữ liệu Đúng 8 Cột Chuẩn Slide 12 Bài 6b

#### Bảng 1: `danh_muc_mon` (Danh mục thực đơn)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_danh_muc</u> | Mã định danh danh mục món | X | | NO | `gen_random_uuid()` | `UUID`, khóa chính |
| 2 | ten_danh_muc | Tên danh mục (vd: Bia hơi & Bia chai) | | | NO | | `VARCHAR(80)`, `UNIQUE` |
| 3 | tram_che_bien | Trạm chế biến mặc định của danh mục | | | NO | | `ENUM station_type` (`QUAY_BIA` \| `BEP_NONG`) |
| 4 | thu_tu | Thứ tự sắp xếp hiển thị thực đơn | | | NO | `1` | `INT`, `CHECK (thu_tu >= 1)` |
| 5 | trang_thai | Trạng thái hoạt động danh mục | | | NO | `TRUE` | `BOOLEAN` (`TRUE`: đang dùng) |
| 6 | created_at | Thời điểm tạo danh mục | | | NO | `NOW()` | `TIMESTAMPTZ` |

#### Bảng 2: `mon_an` (Món ăn / Đồ uống)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_mon</u> | Mã định danh món ăn / đồ uống | X | | NO | `gen_random_uuid()` | `UUID`, khóa chính |
| 2 | ma_mon_code | Mã hiển thị phân đoạn (`M-BIA01`, `M-BC01`) | | | NO | | `VARCHAR(20)`, `UNIQUE` |
| 3 | ten_mon | Tên món hiển thị trên menu & KDS | | | NO | | `VARCHAR(120)`, `CHECK (length(btrim(ten_mon)) > 0)` |
| 4 | ma_danh_muc | Mã danh mục chứa món | | X | NO | | `UUID`, `REFERENCES danh_muc_mon(ma_danh_muc) ON DELETE RESTRICT` |
| 5 | don_vi_tinh | Đơn vị tính (`Cốc`, `Bình`, `Đĩa`, `Con`, `Nồi`) | | | NO | | `VARCHAR(30)`, không được rỗng |
| 6 | don_gia | Đơn giá bán hiện hành (VNĐ) | | | NO | | `NUMERIC(12,0)`, `CHECK (don_gia > 0)` (chặn món `0đ`) |
| 7 | con_mon | Cờ trạng thái phục vụ (`TRUE`: còn, `FALSE`: hết) | | | NO | `TRUE` | `BOOLEAN`, khóa bởi QT2 |
| 8 | so_luong_con_lai | Số suất giới hạn trong ca (tùy chọn) | | | YES | `NULL` | `INT`, `NULL` = gạt tay; `>= 0` = tự trừ tồn & khóa ở `0` |
| 9 | mo_ta | Mô tả chi tiết món ăn | | | YES | `NULL` | `TEXT` |
| 10 | created_at | Thời điểm tạo món | | | NO | `NOW()` | `TIMESTAMPTZ` |
| 11 | updated_at | Thời điểm cập nhật gần nhất | | | NO | `NOW()` | `TIMESTAMPTZ`, tự cập nhật bởi trigger |

#### Bảng 3: `phieu_che_bien` (Phiếu điều phối KDS Bếp nóng / Quầy bia)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_phieu</u> | Mã định danh phiếu KDS | X | | NO | `gen_random_uuid()` | `UUID`, khóa chính |
| 2 | ma_don | Mã đơn phục vụ phát sinh phiếu | | X | NO | | `UUID`, `REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE` |
| 3 | ma_chi_tiet | Mã dòng chi tiết order (chống gửi trùng) | | X | NO | | `UUID`, `UNIQUE`, `REFERENCES chi_tiet_order(ma_chi_tiet)` |
| 4 | ma_mon | Mã món ăn cần chế biến / rót | | X | NO | | `UUID`, `REFERENCES mon_an(ma_mon) ON DELETE RESTRICT` |
| 5 | so_ban | Số bàn hiển thị trên màn hình KDS | | | NO | | `VARCHAR(20)`, phi chuẩn có chủ đích |
| 6 | dot_goi | Số thứ tự đợt gọi (`1, 2, 3...`) | | | NO | `1` | `INT`, `CHECK (dot_goi >= 1)` |
| 7 | so_luong | Số lượng cần làm | | | NO | | `INT`, `CHECK (so_luong > 0)` |
| 8 | ghi_chu | Ghi chú riêng cho Bếp/Quầy bia | | | YES | `NULL` | `TEXT` (*ít cay, không hành...*) |
| 9 | tram_che_bien | Trạm tiếp nhận phiếu (`QUAY_BIA` \| `BEP_NONG`) | | | NO | | `ENUM station_type` |
| 10 | trang_thai | Tiến độ chế biến trên KDS | | | NO | `'CHO_CHE_BIEN'` | `ENUM kds_status` |
| 11 | nguoi_xu_ly | Mã nhân viên Bếp/Quầy bia xử lý phiếu | | X | YES | `NULL` | `UUID`, `REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL` |
| 12 | thoi_gian_tao | Thời điểm phiếu đẩy xuống KDS | | | NO | `NOW()` | `TIMESTAMPTZ` |
| 13 | thoi_gian_cap_nhat | Thời điểm đổi trạng thái gần nhất | | | NO | `NOW()` | `TIMESTAMPTZ`, tự cập nhật bởi trigger |

### 4.3. Ràng buộc Toàn vẹn, Chỉ mục, Trigger & 4 Kiểm soát An toàn
- **Ràng buộc tĩnh (Slide 10 Bài 6b):** `don_gia > 0`, `so_luong > 0`, `dot_goi >= 1`, `so_luong_con_lai >= 0`, `UNIQUE(ma_chi_tiet)`, `ON DELETE RESTRICT` trên `ma_danh_muc` & `ma_mon`.
- **Ràng buộc động & 3 Trigger (`003_m3_menu_kds.sql`, Slide 15 Bài 6b):**
  1. `trg_m3_sync_stock_availability`: khi `so_luong_con_lai = 0`, tự ép `con_mon = FALSE`.
  2. `trg_m3_mark_item_out_of_stock` (**QT2**): khi `phieu_che_bien.trang_thai` chuyển sang `'HET_MON'`, tự khóa `mon_an.con_mon = FALSE` (giữ nguyên các phiếu `CHO_CHE_BIEN` cũ).
  3. `trg_m3_touch_phieu_updated_at`: tự cập nhật `thoi_gian_cap_nhat = NOW()`.
- **4 Chỉ mục (Slide 14 Bài 6b):** `idx_mon_an_danh_muc_con_mon`, `idx_phieu_kds_tram_trang_thai`, `idx_phieu_kds_ma_don`, `idx_phieu_kds_ma_mon_cho`.
- **4 Kiểm soát an toàn (Slide 14 Bài 6a):** *Tính chính xác* (Pydantic `gt=0`, DB `CHECK`), *Tính an toàn* (JWT Bearer + `require_roles` + Supabase RLS), *Tính bí mật* (chỉ authenticated mới xem được menu/phiếu, chặn sửa giá trái quyền), *Tính toàn vẹn* (Idempotent `ma_chi_tiet UNIQUE`, State Machine theo trạm, đồng bộ 2 chiều M2 ↔ M3).

### 4.4. Thiết kế Giao thức REST API Module 3 (`/api/v1`)

| Method | Endpoint | Quyền (RBAC) | Chức năng |
| :---: | :--- | :--- | :--- |
| `GET` | `/api/v1/menu/health`, `/api/v1/kds/health` | Public | Kiểm tra trạng thái sẵn sàng Module 3 |
| `GET` | `/api/v1/menu/categories` | Tất cả 4 vai trò | Lấy danh sách danh mục món |
| `POST/PATCH/DELETE` | `/api/v1/menu/categories/{id}` | `QUAN_LY` | `3.1` Thêm/sửa/xóa danh mục (chặn xóa nếu còn món) |
| `GET` | `/api/v1/menu/items` | Tất cả 4 vai trò | Lọc thực đơn theo trạm, danh mục, còn món, từ khóa |
| `POST/PATCH/DELETE` | `/api/v1/menu/items/{ma_mon}` | `QUAN_LY` | `3.1` CRUD món ăn (`don_gia > 0`, tồn kho tùy chọn) |
| `PATCH` | `/api/v1/menu/items/{ma_mon}/availability` | `BEP_QUAY_BIA`, `QUAN_LY` | `3.2` Bật/tắt `con_mon` & `so_luong_con_lai` (khóa sửa giá) |
| `GET` | `/api/v1/kds/tickets` | Tất cả 4 vai trò | `3.3/3.4` Lấy hàng đợi KDS tách theo `station` |
| `POST` | `/api/v1/kds/dispatch` | `PHUC_VU`, `QUAN_LY` | Đẩy phiếu KDS idempotent theo đợt gọi |
| `PATCH` | `/api/v1/kds/tickets/{ma_phieu}/status` | `BEP_QUAY_BIA`, `QUAN_LY` (+`PHUC_VU` hủy chờ) | Cập nhật tiến độ KDS (`QUAY_BIA` 1 chạm / `BEP_NONG` 2 bước / `HET_MON`) |

---

## CHƯƠNG 5: CÀI ĐẶT MÔ PHỎNG & KẾT QUẢ KIỂM THỬ

- **Backend:** FastAPI (`m3_menu_kds`), Dual Repository (`LocalSQLiteM3Repository` & `SupabaseM3Repository`).
- **Frontend:** Next.js App Router (`/menu`, `/kds`) tích hợp Supabase Realtime + fallback polling `8s`.
- **Dữ liệu mẫu (`supabase/migrations/005_seed.sql`):** Idempotent cho M1 (`3` khu vực, `10` bàn), M3 (`4` danh mục, `15` món bia hơi/đồ nhắm) và đơn mẫu `DPV-SEED-001` trên `SV-01` (2 đợt gọi + phiếu KDS tách 2 trạm), tự động gắn FK liên phân hệ qua `fn_m3_attach_m2_fks()` / `fn_m2_attach_m3_fk()`.
- **Kết quả kiểm thử tự động (`python -m pytest -v`, ngày `2026-12-18` trên `c6b23ad`):** **`74/74 PASS`** trên đủ **5 test suites** (`Stage 1`: `4`, `M1`: `3`, `M2`: `4`, `M3`: `5`, `M4`: `58` — `0` lỗi).
- **Kiểm thử chéo 4 phân hệ (`docs/shared/QA_Cheo.md`):** **`4/4 PASS`** (`PT-01..PT-04`, `57` OpenAPI endpoints không xung đột route; ghi nhận `INT-01` & `INT-02` trong `docs/shared/BugLog.md`).
