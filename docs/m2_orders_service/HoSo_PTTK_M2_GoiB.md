# HỒ SƠ PHÂN TÍCH & THIẾT KẾ HỆ THỐNG — PHÂN HỆ 2 (GÓI B)
**Phục vụ tại bàn, Gọi món nhiều đợt, Hủy món có kiểm soát & Biến động bàn**

- **Thành viên phụ trách:** Nguyễn Công Huy — MSSV: `202418914` (Nhóm 11 — MI3120, ĐHBK Hà Nội)
- **Phạm vi:** Chức năng `2.1` → `2.4`; 4 bảng Single-Writer (`don_phuc_vu`, `don_phuc_vu_ban`, `chi_tiet_order`, `lich_su_ban`); API `/api/v1/orders/*`; màn hình `/service`.
- **Bộ file sơ đồ nguồn chỉnh sửa trực tiếp (100% Editable):**
  - Activity Diagram (Swimlanes): `docs/m2_orders_service/M2_Activity_Swimlanes.drawio`
  - Use Case phân rã M2 & SSD: `docs/m2_orders_service/M2_UseCase_va_SSD.drawio`
  - Mô hình ER 3 mức (Peter Chen): `docs/m2_orders_service/M2_ER_3Muc_PeterChen.drawio`
  - ER Hạn chế (`dbdiagram.io`): `docs/m2_orders_service/schema_m2.dbml`
  - OOAD (BCE, Sequence, Communication, Statechart, Package/Design Class): `docs/m2_orders_service/M2_OOAD_BCE_Sequence_Comm_Class.drawio`
  - Wireframe giao diện: `docs/m2_orders_service/M2_Wireframe_GiaoDien.drawio`

---

## CHƯƠNG 1: ĐẶC TẢ YÊU CẦU & USE CASE PHÂN HỆ 2 (Bài 2, 7, A1, A2)

### 1.1. Mô hình hóa 3 Quy trình Nghiệp vụ Cốt lõi của Phân hệ 2 (Activity Swimlanes)
*(Chi tiết biểu đồ phân làn có đúng 1 nút khởi đầu `●`, phân biệt rạch ròi Merge `◇` và Fork/Join thanh đen đặc tại `M2_Activity_Swimlanes.drawio`)*:
- **Quy trình 2 — Phục vụ bàn & Gọi món nhiều đợt (`2.1` + `2.2`):** Phục vụ chọn bàn trống/đã đặt → Mở đơn phục vụ (`DANG_MO`, bàn chuyển `DANG_PHUC_VU`) → Chọn món & nhập ghi chú → Hệ thống kiểm tra `QT2` (còn món/tồn kho), chụp cứng đơn giá `QT3` → **Fork** tách song song sang làn **Quầy rót bia (`QUAY_BIA`)** và **Bếp nóng (`BEP_NONG`)** → **Join** cập nhật tiến độ lên màn hình Phục vụ → Lặp gọi thêm Đợt 2, 3... cho tới khi báo Thu ngân thanh toán.
- **Quy trình 3 — Chuyển bàn, Gộp bàn & Tách bàn/đơn (`2.4`):** Phục vụ chọn loại biến động (`[Chuyển bàn]` / `[Gộp bàn]` / `[Tách bàn/đơn]`) → Hệ thống kiểm tra `QT1` → Thực thi giao dịch nguyên tử cập nhật `don_phuc_vu_ban`, `chi_tiet_order`, gọi `ITableAuthService` đổi trạng thái bàn và ghi `lich_su_ban`.
- **Quy trình 4 — Hủy món có kiểm soát (`2.3`):** Phục vụ chọn dòng món cần hủy → Hệ thống kiểm tra trạng thái món:
  - `[CHO_CHE_BIEN]`: Phục vụ nhập lý do và hủy trực tiếp, đồng bộ hủy phiếu KDS.
  - `[DANG_LAM hoặc DA_RA_MON]`: Bật hộp thoại **Inline Manager Override** → Quản lý nhập tài khoản/mật khẩu xác nhận + Lý do hủy → Hệ thống xác thực vai trò `QUAN_LY` → Lưu `nguoi_duyet_huy`, `ly_do_huy`, `thoi_gian_huy` vào `chi_tiet_order`.

### 1.2. Đặc tả Chi tiết 4 Use Case Chính (Đúng 9 Mục Chuẩn Slide 13 Bài 7)

#### UC-M2-01: Mở bàn & Tiếp nhận khách (`2.1`)
1. **Tên:** Mở bàn & Tiếp nhận khách (`UC-M2-01`).
2. **Mô tả ngắn gọn:** Cho phép Nhân viên Phục vụ (hoặc Quản lý) mở một đơn phục vụ mới cho một bàn hoặc cụm bàn sẵn sàng, ghi nhận số khách và chuyển trạng thái bàn sang đang phục vụ.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Tác nhân chọn chức năng Mở bàn mới và chọn 1 (hoặc nhiều) bàn ở trạng thái `TRONG` hoặc `DA_DAT`.
     2. Tác nhân nhập số lượng khách, liên kết phiếu đặt bàn (nếu khách đặt trước) và ghi chú.
     3. Tác nhân xác nhận mở bàn.
     4. Hệ thống kiểm tra quy tắc `QT1` (các bàn đều sẵn sàng và chưa thuộc đơn nào đang mở).
     5. Hệ thống sinh mã đơn phân đoạn (`DPV-YYYYMMDD-NNN`), tạo bản ghi `don_phuc_vu` (`DANG_MO`, `dot_hien_tai = 0`) và các bản ghi `don_phuc_vu_ban` (`dang_phuc_vu = TRUE`).
     6. Hệ thống gọi `ITableAuthService` cập nhật trạng thái các bàn sang `DANG_PHUC_VU` (và check-in phiếu đặt bàn nếu có), ghi nhật ký `MO_BAN` vào `lich_su_ban` và trả về chi tiết đơn vừa mở.
   - **Luồng phụ / Ngoại lệ:**
     - *E1 (Vi phạm QT1):* Nếu có bàn đang `DANG_PHUC_VU` hoặc `CHO_THANH_TOAN`, hệ thống từ chối (`409 Conflict`) và giữ nguyên dữ liệu.
     - *E2 (Số khách không hợp lệ):* Nếu `so_khach <= 0`, hệ thống báo lỗi `422` và yêu cầu nhập lại.
4. **Các quan hệ:** Khởi phát bởi tác nhân chính `Nhân viên Phục vụ` (hoặc `Quản lý`); tương tác tác nhân phụ/hệ thống `Hệ thống Quản lý Bàn (M1)`; `«include»` Use Case `Đăng nhập hệ thống`.
5. **Các biểu đồ hoạt động:** Xem Tab 1 — `M2_Activity_Swimlanes.drawio`.
6. **Các yêu cầu đặc biệt:** Cưỡng chế chống mở trùng đồng thời (concurrency) bằng partial unique index `uq_m2_qt1_ban_dang_mo`; thời gian phản hồi < 500ms.
7. **Tiền điều kiện:** Nhân viên đã đăng nhập với vai trò `PHUC_VU` hoặc `QUAN_LY`; có ít nhất 1 bàn ở trạng thái `TRONG` hoặc `DA_DAT`.
8. **Hậu điều kiện:** Đơn phục vụ mới ở trạng thái `DANG_MO`, các bàn chọn chuyển sang `DANG_PHUC_VU`, có bản ghi `MO_BAN` trong `lich_su_ban`.
9. **Các biểu đồ khác:** Biểu đồ Use Case phân rã M2 (`M2_UseCase_va_SSD.drawio`).

#### UC-M2-02: Ghi nhận gọi món theo đợt (`2.2`)
1. **Tên:** Ghi nhận gọi món theo đợt (`UC-M2-02`).
2. **Mô tả ngắn gọn:** Cho phép Phục vụ ghi nhận nhiều đợt gọi món liên tiếp (Đợt 1, 2, 3...) cho một đơn đang mở, cố định đơn giá (`QT3`) và tự động tách phiếu gửi xuống Quầy rót bia và Bếp nóng.
3. **Luồng các sự kiện:**
   - **Luồng chính:**
     1. Tác nhân chọn một đơn phục vụ đang ở trạng thái `DANG_MO`.
     2. Hệ thống hiển thị thực đơn hiện hành kèm trạng thái còn/hết món (`con_mon`, `so_luong_con_lai`).
     3. Tác nhân chọn các món, nhập số lượng và ghi chú chế biến (vd: *ít cay, không hành, rót ít bọt*).
     4. Tác nhân xác nhận gửi đợt gọi mới.
     5. Hệ thống gọi `IMenuKdsService.get_menu_item_snapshot()` kiểm tra `QT2` (món còn hàng và đủ tồn kho) cho toàn bộ món trong đợt.
     6. Hệ thống tăng `dot_hien_tai = dot_hien_tai + 1`, lưu các dòng vào `chi_tiet_order` với đơn giá cố định `don_gia_tai_thoi_diem_goi` (`QT3`).
     7. Hệ thống gọi `IMenuKdsService.dispatch_order_items()` tự động tạo phiếu `phieu_che_bien` tách sang trạm `QUAY_BIA` và `BEP_NONG`, sau đó trả về đơn đã cập nhật tổng tạm tính.
   - **Luồng phụ / Ngoại lệ:**
     - *E1 (Vi phạm QT2):* Có món bị đánh dấu hết hàng hoặc số lượng gọi vượt `so_luong_con_lai` → hệ thống báo lỗi `409`, hủy giao dịch gửi đợt để phục vụ điều chỉnh.
     - *E2 (Đơn không ở `DANG_MO`):* Từ chối thêm món (`409`).
4. **Các quan hệ:** Tác nhân chính `Nhân viên Phục vụ`; tác nhân phụ `Quầy rót bia`, `Bếp nóng`; `«extend»` từ `UC-M2-03` (Điều chỉnh & Hủy món).
5. **Các biểu đồ hoạt động:** Xem Tab 1 — `M2_Activity_Swimlanes.drawio`.
6. **Các yêu cầu đặc biệt:** `dispatch_order_items` phải đảm bảo idempotent theo khóa `ma_chi_tiet UNIQUE` chống gửi trùng phiếu khi mạng lag.
7. **Tiền điều kiện:** Đơn phục vụ tồn tại và ở trạng thái `DANG_MO`.
8. **Hậu điều kiện:** `dot_hien_tai` tăng thêm 1; các dòng `chi_tiet_order` có trạng thái `CHO_CHE_BIEN` với giá chốt cứng; phiếu KDS tương ứng xuất hiện đúng trạm `QUAY_BIA` / `BEP_NONG`.
9. **Các biểu đồ khác:** SSD Gọi món nhiều đợt (`M2_UseCase_va_SSD.drawio`), Sequence & Communication (`M2_OOAD_BCE_Sequence_Comm_Class.drawio`).

#### UC-M2-03: Điều chỉnh & Hủy món có kiểm soát (`2.3`)
1. **Tên:** Điều chỉnh & Hủy món có kiểm soát (`UC-M2-03`).
2. **Mô tả ngắn gọn:** Cho phép sửa số lượng/ghi chú món chưa chế biến và hủy món theo phân cấp kiểm soát chống thất thoát (Inline Manager Override cho món đang làm / đã ra bàn).
3. **Luồng các sự kiện:**
   - **Luồng chính (Hủy món có Quản lý duyệt):**
     1. Tác nhân chọn dòng món trên đơn cần hủy và bấm Hủy món.
     2. Hệ thống kiểm tra trạng thái món thấy đang ở `DANG_LAM` hoặc `DA_RA_MON`.
     3. Hệ thống hiển thị hộp thoại yêu cầu nhập Lý do hủy và thông tin xác thực Quản lý (tài khoản & mật khẩu).
     4. Quản lý nhập thông tin xác thực tại chỗ và xác nhận.
     5. Hệ thống xác thực tài khoản Quản lý qua M1 Auth (đảm bảo `vai_tro = QUAN_LY`, đang hoạt động).
     6. Hệ thống cập nhật dòng `chi_tiet_order` sang `DA_HUY`, lưu `nguoi_duyet_huy`, `ly_do_huy`, `thoi_gian_huy`, đồng bộ hủy phiếu KDS và tính lại tổng tạm tính.
   - **Luồng phụ / Ngoại lệ:**
     - *A1 (Món còn `CHO_CHE_BIEN`):* Phục vụ được sửa số lượng/ghi chú trực tiếp hoặc hủy trực tiếp chỉ cần nhập lý do (không cần Quản lý xác thực).
     - *A2 (Người đang đăng nhập là `QUAN_LY`):* Cho phép duyệt hủy trực tiếp chỉ cần nhập lý do.
     - *E1 (Sai tài khoản/mật khẩu hoặc không phải `QUAN_LY`):* Hệ thống chặn `403 Forbidden`, giữ nguyên dòng món.
4. **Các quan hệ:** Tác nhân chính `Nhân viên Phục vụ`; tác nhân phối hợp `Quản lý`; `«extend»` vào `UC-M2-02`.
5. **Các biểu đồ hoạt động:** Xem Tab 3 — `M2_Activity_Swimlanes.drawio`.
6. **Các yêu cầu đặc biệt:** Bảo vệ 2 lớp — kiểm tra tại Service và cưỡng chế bằng trigger PostgreSQL `trg_m2_guard_cancel_approval`.
7. **Tiền điều kiện:** Dòng `chi_tiet_order` chưa ở trạng thái `DA_HUY` hoặc `HET_MON`; đơn chưa đóng.
8. **Hậu điều kiện:** Dòng món chuyển `DA_HUY`, bị loại khỏi tổng tạm tính, lưu đầy đủ vết kiểm toán.
9. **Các biểu đồ khác:** SSD Hủy món (`M2_UseCase_va_SSD.drawio`), Sequence & Communication Hủy món (`M2_OOAD_BCE_Sequence_Comm_Class.drawio`).

#### UC-M2-04: Xử lý biến động bàn — Chuyển / Gộp / Tách (`2.4`)
1. **Tên:** Xử lý biến động bàn — Chuyển / Gộp / Tách (`UC-M2-04`).
2. **Mô tả ngắn gọn:** Xử lý linh hoạt các tình huống giờ cao điểm: chuyển đơn sang bàn trống, ghép thêm bàn trống hoặc gộp 2 đơn đang mở, tách bàn hoặc tách một phần món sang đơn con thanh toán riêng tại chỗ mà vẫn tuân thủ tuyệt đối `QT1`.
3. **Luồng các sự kiện:**
   - **Luồng chính (Chuyển bàn):**
     1. Tác nhân chọn đơn đang hoạt động và chọn chức năng Chuyển bàn.
     2. Tác nhân chọn bàn nguồn trong đơn và bàn đích ở trạng thái `TRONG`.
     3. Hệ thống kiểm tra `QT1` trên bàn đích.
     4. Hệ thống cập nhật `don_phuc_vu_ban` (đóng liên kết bàn nguồn `dang_phuc_vu = FALSE`, gắn bàn đích `dang_phuc_vu = TRUE`).
     5. Hệ thống gọi `ITableAuthService` trả bàn nguồn về `TRONG` và khóa bàn đích sang `DANG_PHUC_VU`, đồng bộ `so_ban` trên phiếu KDS chưa ra món.
     6. Hệ thống ghi sự kiện `CHUYEN_BAN` vào `lich_su_ban` và trả về chi tiết đơn mới.
   - **Luồng phụ / Biến thể:**
     - *A1 (Gộp bàn / Gộp đơn):* (a) Ghép thêm 1 hoặc nhiều bàn `TRONG` vào `don_phuc_vu_ban`; hoặc (b) Gộp toàn bộ bàn và món từ đơn mở B sang đơn đích A, chuyển đơn B sang `DA_HUY` kèm `don_gop_vao_id = A`, ghi `GOP_BAN`.
     - *A2 (Tách bàn sang bàn đích `TACH_BAN`):* Chọn bàn `TRONG` (hoặc tách 1 bàn khỏi cụm đã gộp) và chọn các món/số lượng cần tách → tạo đơn mới `DANG_MO` có `don_goc_id`, chuyển/nhân bản dòng món, ghi `TACH_BAN`.
     - *A3 (Tách đơn thanh toán tại chỗ `TACH_DON_TAI_CHO`):* Tạo đơn con ở trạng thái `CHO_THANH_TOAN` gắn `don_goc_id`, không chiếm bàn vật lý (0 bản ghi active trên `don_phuc_vu_ban`) → 100% tuân thủ `QT1`, ghi `TACH_DON`.
     - *E1 (Tách 100% món hoặc vượt số lượng hiện có):* Báo lỗi `400 Bad Request`.
4. **Các quan hệ:** Tác nhân chính `Nhân viên Phục vụ` (hoặc `Thu ngân`, `Quản lý`); tương tác `ITableAuthService` (M1) và `IMenuKdsService` (M3).
5. **Các biểu đồ hoạt động:** Xem Tab 2 — `M2_Activity_Swimlanes.drawio`.
6. **Các yêu cầu đặc biệt:** Toàn bộ bước tháo/gắn bàn và chuyển món thực hiện nguyên tử (ACID), không mất đơn giá chốt `QT3`.
7. **Tiền điều kiện:** Đơn nguồn ở trạng thái `DANG_MO` hoặc `CHO_THANH_TOAN`.
8. **Hậu điều kiện:** Trạng thái các bàn và liên kết `don_phuc_vu_ban` đồng bộ tuyệt đối, có log trong `lich_su_ban`.
9. **Các biểu đồ khác:** Statechart `DonPhucVu` (`M2_OOAD_BCE_Sequence_Comm_Class.drawio`).

### 1.3. Yêu cầu Phi chức năng Phân hệ 2 (Chuẩn FURPS+ — Slide 18 Bài 7)
- **Functionality (Chức năng & Bảo mật):** Phân quyền RBAC chặt qua Bearer JWT (`PHUC_VU`/`QUAN_LY` mở bàn & gọi món; `QUAN_LY` duyệt hủy món đã làm; `THU_NGAN`/`QUAN_LY` đóng đơn đã thanh toán); RLS bật trên toàn bộ 4 bảng PostgreSQL.
- **Usability (Tính khả dụng):** Màn hình `/service` thiết kế tối giản độ tương phản cao, nút chạm tối thiểu `44×44px`, thao tác gửi đợt mới ≤ 3 chạm.
- **Reliability (Tính tin cậy):** Idempotent KDS dispatch theo `ma_chi_tiet UNIQUE`; ràng buộc `QT1` & kiểm soát hủy món bảo vệ kép ở cả tầng API và tầng CSDL.
- **Performance (Hiệu năng):** Truy vấn danh sách đơn và gửi đợt gọi món < 500ms với ≥ 50 bàn hoạt động đồng thời; hỗ trợ Supabase Realtime.
- **Supportability & Design Constraints:** Tương tác liên phân hệ hoàn toàn qua `backend/app/contracts/*` (`IOrderService`, `ITableAuthService`, `IMenuKdsService`), không phá enum `000_shared_enums.sql`.

---

## CHƯƠNG 2: PHÂN TÍCH DỮ LIỆU — MÔ HÌNH ER 3 MỨC PHÂN HỆ 2 (Bài 4)

### 2.1. Quy ước Mã hóa Đối tượng (5 Tiêu chuẩn — Slide 4 Bài 4)
- **Mã đơn phục vụ hiển thị (`ma_don_code`):** Áp dụng **Mã hóa phân đoạn** dạng `DPV-YYYYMMDD-NNN` (VD: `DPV-20261217-001` — `DPV` = Đơn phục vụ, `YYYYMMDD` = ngày mở đơn, `NNN` = số thứ tự tăng trong ngày).
  - Đạt đủ 5 tiêu chuẩn: Không nhập nhằng (`UNIQUE`), thích hợp đối chiếu bill nhanh, mở rộng được 999+ đơn/ngày, ngắn gọn (16 ký tự), gợi ý rõ ngày & loại chứng từ.
- **Khóa chính kỹ thuật (`ma_don`, `ma_don_ban`, `ma_chi_tiet`, `ma_lich_su`):** Dùng `UUID v4` (`gen_random_uuid()`) đồng nhất với M1, M3, M4 để tránh lộ quy mô dữ liệu và hỗ trợ phân tán/Supabase.

### 2.2. Quá trình Biến đổi ER 3 Mức (Chi tiết sơ đồ tại `M2_ER_3Muc_PeterChen.drawio` & `schema_m2.dbml`)
1. **Mức 1 — ER Mở rộng:**
   - Thực thể `Đơn phục vụ` chứa thuộc tính đa trị `{Danh sách món gọi theo đợt}` và liên kết nhiều–nhiều `M–N` với thực thể `Bàn` (1 đơn có thể gộp nhiều bàn; 1 bàn qua nhiều lượt có nhiều đơn).
   - Thực thể `Chi tiết hủy` có quan hệ tổng quát hóa/thuộc tính phức hợp `{Thông tin duyệt hủy: Người duyệt, Lý do, Thời gian}`.
2. **Mức 2 — ER Kinh điển (Áp dụng Quy tắc 1–4, Slides 10–11 Bài 4):**
   - Áp dụng **Quy tắc 1** (tách thuộc tính đa trị): Tách `{Danh sách món gọi theo đợt}` thành thực thể `Chi tiết order` nối `1 — 0..*` với `Đơn phục vụ` và `0..* — 1` với `Món ăn`.
   - Áp dụng **Quy tắc 3** (làm phẳng thuộc tính phức hợp): Trải phẳng `{Thông tin duyệt hủy}` thành các thuộc tính sơ đẳng `nguoi_duyet_huy`, `ly_do_huy`, `thoi_gian_huy` trên `Chi tiết order`.
   - Áp dụng **Quy tắc 4.1** (gộp thực thể con lên cha với thuộc tính phân loại): Gộp các sự kiện biến động bàn (`Mở bàn`, `Chuyển bàn`, `Gộp bàn`, `Tách bàn`, `Tách đơn`) vào 1 thực thể `Lịch sử bàn` với thuộc tính phân loại `loai_bien_dong`.
3. **Mức 3 — ER Hạn chế (Áp dụng Quy tắc 5–6, Slides 13–14 Bài 4):**
   - Áp dụng **Quy tắc 6** (thực thể hóa liên kết `M–N`): Biến đổi liên kết `M–N` giữa `Đơn phục vụ` và `Bàn` thành thực thể liên kết `don_phuc_vu_ban` mang 2 khóa ngoại `ma_don` và `ma_ban`, nối bằng 2 liên kết `1 — *`.
   - Toàn bộ lược đồ chỉ còn liên kết 2 ngôi `1 — *` (không còn `M–N` hay `N-ary`), mở chỉnh sửa trực tiếp tại `schema_m2.dbml`.

---

## CHƯƠNG 3: PHÂN TÍCH HƯỚNG ĐỐI TƯỢNG PHÂN HỆ 2 (Bài 8, 9, A3)

### 3.1. Phân tích Use Case theo 3 Lớp BCE (`Lesson9`)
- **`<<boundary>>` (Lớp biên — 1 lớp/cặp Actor–UseCase):** `ManHinhPhucVuBan` (UI tổng cho `2.1`, `2.2`, `2.4`), `HopThoaiMoBan`, `HopThoaiDuyetHuyMon` (Inline Manager Override), và giao diện hệ thống ngoài/phân hệ khác (`ITableAuthService`, `IMenuKdsService`).
- **`<<control>>` (Lớp điều khiển):** `MoBanController`, `GoiMonController`, `HuyMonController`, `BienDongBanController` (trong giai đoạn Thiết kế lớp — Bài 10/13 — hợp nhất có chủ đích vào lớp điều phối thống nhất `M2OrderService` cài đặt `IOrderService`).
- **`<<entity>>` (Lớp thực thể):** `DonPhucVu`, `DonPhucVuBan`, `ChiTietOrder`, `LichSuBan` (kết hợp tham chiếu thực thể dùng chung `Ban`, `MonAn`, `NhanVien`).
- **Tuân thủ quy tắc BCE:** `Actor` chỉ gọi `<<boundary>>`, `<<boundary>>` chỉ gọi `<<control>>`, `<<control>>` thao tác `<<entity>>` và `<<Interface>>`; tuyệt đối không để `<<boundary>>` truy cập thẳng `<<entity>>`. Mọi đường `Link` trên Communication Diagram đều tương ứng `Association` trên Analysis Class Diagram (*"Relationship for every link!"*).

### 3.2. Định lượng Cơ chế Phân tích (`Lesson9` Slide 35)
- **Persistency (`DonPhucVu`, `ChiTietOrder`, `LichSuBan`):** Kích thước ~1–4 KB/đơn; sản lượng cao điểm ~150–300 đơn/ngày (~1.500–3.000 dòng `chi_tiet_order`/ngày); tần suất đọc cao (~200–500 lượt/giờ khi đồng bộ KDS & phục vụ bàn).
- **Transaction & Concurrency:** Yêu cầu ACID nghiêm ngặt cho thao tác mở bàn, chuyển/gộp/tách bàn và trừ tồn kho món giới hạn.

---

## CHƯƠNG 4: THIẾT KẾ HỆ THỐNG, CSDL 3NF & REST API PHÂN HỆ 2 (Bài 6a, 6b, 10–13)

### 4.1. Chứng minh Chuẩn hóa 3NF & Phi chuẩn hóa Có chủ đích (`Lesson6b`)
- **Đạt 1NF:** Mọi cột trên 4 bảng đều nhận giá trị nguyên tử (đã tách danh sách bàn ra `don_phuc_vu_ban` và danh sách món theo đợt ra `chi_tiet_order`).
- **Đạt 2NF:** Cả 4 bảng đều dùng khóa chính đơn (`UUID`), nên mọi thuộc tính không khóa đều phụ thuộc hàm sơ đẳng vào khóa chính.
- **Đạt 3NF:** Không có phụ thuộc hàm bắc cầu trên dữ liệu nghiệp vụ chuẩn (thông tin bàn/khu vực lấy qua `ma_ban`, thông tin nhân viên lấy qua `ma_nv`, thông tin thực đơn hiện hành lấy qua `ma_mon`).
- **Phi chuẩn hóa có chủ đích (Slide 13 Bài 6b):** Trên `chi_tiet_order` lưu kèm `ten_mon_snapshot`, `don_vi_tinh_snapshot`, `tram_che_bien`, `don_gia_tai_thoi_diem_goi` (bắt buộc bởi **QT3** để chốt cứng lịch sử giá/tên món tại thời điểm gọi) và cột tính sẵn `thanh_tien GENERATED ALWAYS AS (so_luong * don_gia_tai_thoi_diem_goi) STORED` (tăng tốc tạm tính mà không bao giờ gây dị thường cập nhật).

### 4.2. Bảng Từ điển Dữ liệu Đúng 8 Cột Chuẩn Slide 12 Bài 6b

#### Bảng 1: `don_phuc_vu` (Đơn phục vụ)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_don</u> | Mã định danh đơn phục vụ | X | | NO | `gen_random_uuid()` | `UUID`, khóa chính tham chiếu bởi M3 & M4 |
| 2 | ma_don_code | Mã đơn hiển thị dạng phân đoạn (`DPV-YYYYMMDD-NNN`) | | | NO | | `VARCHAR(30)`, `UNIQUE` |
| 3 | ma_nv | Mã nhân viên mở đơn phục vụ | | X | YES | `NULL` | `UUID`, `REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL` |
| 4 | ma_dat_ban | Mã phiếu đặt bàn liên kết (nếu mở từ đặt bàn) | | X | YES | `NULL` | `UUID`, `REFERENCES dat_ban(ma_dat_ban) ON DELETE SET NULL` |
| 5 | so_khach | Số lượng khách phục vụ trên đơn | | | NO | `1` | `INT`, `CHECK (so_khach > 0)` |
| 6 | dot_hien_tai | Số thứ tự đợt gọi món gần nhất (`0, 1, 2, 3...`) | | | NO | `0` | `INT`, `CHECK (dot_hien_tai >= 0)` |
| 7 | trang_thai | Trạng thái đơn: `DANG_MO`, `CHO_THANH_TOAN`, `DA_THANH_TOAN`, `DA_HUY` | | | NO | `'DANG_MO'` | `ENUM order_status` (`000_shared_enums.sql`) |
| 8 | don_goc_id | Mã đơn cha nếu đơn này được tách ra (tách bàn / tách đơn tại chỗ) | | X | YES | `NULL` | `UUID`, `REFERENCES don_phuc_vu(ma_don)`, `CHECK (don_goc_id <> ma_don)` |
| 9 | don_gop_vao_id | Mã đơn đích nếu đơn này đã bị gộp (đơn chuyển `DA_HUY`) | | X | YES | `NULL` | `UUID`, `REFERENCES don_phuc_vu(ma_don)`, `CHECK (don_gop_vao_id <> ma_don)` |
| 10 | ghi_chu | Ghi chú chung của đơn phục vụ | | | YES | `NULL` | `TEXT` |
| 11 | thoi_gian_mo | Thời điểm mở đơn phục vụ | | | NO | `NOW()` | `TIMESTAMPTZ` |
| 12 | thoi_gian_dong | Thời điểm đóng đơn (thanh toán hoặc hủy/gộp) | | | YES | `NULL` | `TIMESTAMPTZ`, `CHECK (thoi_gian_dong >= thoi_gian_mo)` |
| 13 | updated_at | Thời điểm cập nhật gần nhất | | | NO | `NOW()` | `TIMESTAMPTZ`, tự cập nhật bởi trigger |

#### Bảng 2: `don_phuc_vu_ban` (Liên kết Đơn phục vụ — Bàn)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_don_ban</u> | Mã bản ghi liên kết đơn — bàn | X | | NO | `gen_random_uuid()` | `UUID` |
| 2 | ma_don | Mã đơn phục vụ | | X | NO | | `UUID`, `REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE` |
| 3 | ma_ban | Mã bàn vật lý | | X | NO | | `UUID`, `REFERENCES ban(ma_ban) ON DELETE RESTRICT`; Partial `UNIQUE(ma_ban) WHERE dang_phuc_vu = TRUE` (QT1) |
| 4 | la_ban_chinh | Cờ đánh dấu bàn chính đại diện đơn (`TRUE`: chính, `FALSE`: bàn ghép) | | | NO | `FALSE` | `BOOLEAN` |
| 5 | dang_phuc_vu | Cờ bàn còn đang gắn với đơn (`TRUE`: đang phục vụ, `FALSE`: đã rời/đóng) | | | NO | `TRUE` | `BOOLEAN` |
| 6 | thoi_gian_gan | Thời điểm gắn bàn vào đơn | | | NO | `NOW()` | `TIMESTAMPTZ` |
| 7 | thoi_gian_roi | Thời điểm rời bàn (chuyển/tách/đóng đơn) | | | YES | `NULL` | `TIMESTAMPTZ`, `CHECK (thoi_gian_roi >= thoi_gian_gan)` |

#### Bảng 3: `chi_tiet_order` (Chi tiết gọi món theo đợt)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_chi_tiet</u> | Mã dòng chi tiết gọi món | X | | NO | `gen_random_uuid()` | `UUID`, M3 `phieu_che_bien.ma_chi_tiet` tham chiếu `UNIQUE` |
| 2 | ma_don | Mã đơn phục vụ chứa dòng món | | X | NO | | `UUID`, `REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE` |
| 3 | ma_mon | Mã món ăn / đồ uống | | X | NO | | `UUID`, `REFERENCES mon_an(ma_mon) ON DELETE RESTRICT` |
| 4 | ten_mon_snapshot | Tên món chụp tại thời điểm gọi | | | NO | | `VARCHAR(120)`, phi chuẩn có chủ đích |
| 5 | don_vi_tinh_snapshot | Đơn vị tính chụp tại thời điểm gọi (Cốc, Bình, Đĩa...) | | | NO | `'Phần'` | `VARCHAR(30)` |
| 6 | tram_che_bien | Trạm chế biến: `QUAY_BIA` hoặc `BEP_NONG` | | | NO | | `ENUM station_type` |
| 7 | dot_goi | Số thứ tự đợt gọi (`1, 2, 3...`) | | | NO | `1` | `INT`, `CHECK (dot_goi >= 1)` |
| 8 | so_luong | Số lượng món gọi | | | NO | | `INT`, `CHECK (so_luong > 0)` |
| 9 | don_gia_tai_thoi_diem_goi | Đơn giá cố định lúc gọi món theo quy tắc QT3 (VNĐ) | | | NO | | `NUMERIC(12,0)`, `CHECK (> 0)` |
| 10 | thanh_tien | Thành tiền dòng món (`so_luong * don_gia_tai_thoi_diem_goi`) | | | NO | `GENERATED` | `NUMERIC(12,0) GENERATED ALWAYS AS ... STORED` |
| 11 | ghi_chu | Ghi chú riêng cho Bếp/Quầy bia | | | YES | `NULL` | `TEXT` |
| 12 | trang_thai | Trạng thái chế biến: `CHO_CHE_BIEN`, `DANG_LAM`, `DA_RA_MON`, `DA_HUY`, `HET_MON` | | | NO | `'CHO_CHE_BIEN'` | `ENUM kds_status` |
| 13 | nguoi_goi | Mã nhân viên phục vụ ghi nhận dòng món | | X | YES | `NULL` | `UUID`, `REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL` |
| 14 | nguoi_duyet_huy | Mã Quản lý xác thực duyệt hủy khi hủy món `DANG_LAM` / `DA_RA_MON` | | X | YES | `NULL` | `UUID`, `REFERENCES nhan_vien(ma_nv)`, cưỡng chế bởi `trg_m2_guard_cancel_approval` |
| 15 | ly_do_huy | Lý do hủy món (bắt buộc khi `trang_thai = 'DA_HUY'`) | | | YES | `NULL` | `TEXT`, `CHECK (trang_thai <> 'DA_HUY' OR length(btrim(ly_do_huy)) > 0)` |
| 16 | thoi_gian_goi | Thời điểm gửi dòng món | | | NO | `NOW()` | `TIMESTAMPTZ` |
| 17 | thoi_gian_huy | Thời điểm hủy dòng món | | | YES | `NULL` | `TIMESTAMPTZ` |
| 18 | updated_at | Thời điểm cập nhật gần nhất | | | NO | `NOW()` | `TIMESTAMPTZ` |

#### Bảng 4: `lich_su_ban` (Nhật ký biến động bàn)

| TT | Tên trường | Diễn giải | PK | FK | NULL | Default | Ghi chú |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | <u>ma_lich_su</u> | Mã bản ghi nhật ký biến động | X | | NO | `gen_random_uuid()` | `UUID` |
| 2 | loai_bien_dong | Loại sự kiện: `MO_BAN`, `CHUYEN_BAN`, `GOP_BAN`, `TACH_BAN`, `TACH_DON`, `YEU_CAU_THANH_TOAN`, `DONG_DON` | | | NO | | `VARCHAR(30)`, `CHECK (loai_bien_dong IN (...))` |
| 3 | ma_don_nguon | Mã đơn phục vụ gốc phát sinh sự kiện | | X | NO | | `UUID`, `REFERENCES don_phuc_vu(ma_don) ON DELETE CASCADE` |
| 4 | ma_don_dich | Mã đơn đích (khi gộp đơn hoặc tách đơn/bàn) | | X | YES | `NULL` | `UUID`, `REFERENCES don_phuc_vu(ma_don) ON DELETE SET NULL` |
| 5 | ma_ban_nguon | Mã bàn nguồn (nếu có) | | X | YES | `NULL` | `UUID`, `REFERENCES ban(ma_ban) ON DELETE SET NULL` |
| 6 | ma_ban_dich | Mã bàn đích (nếu có) | | X | YES | `NULL` | `UUID`, `REFERENCES ban(ma_ban) ON DELETE SET NULL` |
| 7 | nguoi_thuc_hien | Mã nhân viên thực hiện thao tác | | X | YES | `NULL` | `UUID`, `REFERENCES nhan_vien(ma_nv) ON DELETE SET NULL` |
| 8 | chi_tiet | Diễn giải cụ thể sự kiện (số bàn, số món tách/gộp...) | | | YES | `NULL` | `TEXT` |
| 9 | thoi_gian | Thời điểm phát sinh biến động | | | NO | `NOW()` | `TIMESTAMPTZ` |

### 4.3. Ràng buộc Toàn vẹn, Chỉ mục, Trigger & 4 Kiểm soát An toàn
- **Ràng buộc tĩnh (4 cấp — Slide 10 Bài 6b):** Miền giá trị (`so_khach > 0`, `so_luong > 0`, `don_gia_tai_thoi_diem_goi > 0`), trên bộ (`thoi_gian_dong >= thoi_gian_mo`, hủy bắt buộc có `ly_do_huy`), trên quan hệ (`uq_m2_qt1_ban_dang_mo` cưỡng chế QT1), tham chiếu đa quan hệ (`FK` sang `nhan_vien`, `ban`, `mon_an`, `dat_ban`).
- **Ràng buộc động & Trigger (Slide 11 & 15 Bài 6b):**
  - `trg_m2_guard_cancel_approval`: Tiền & hậu đề kiểm tra khi chuyển `DANG_LAM`/`DA_RA_MON` → `DA_HUY` bắt buộc `nguoi_duyet_huy` thuộc vai trò `QUAN_LY`.
  - `trg_m2_release_tables_on_order_close`: Luật ứng xử tự giải phóng `don_phuc_vu_ban.dang_phuc_vu = FALSE` ngay khi đơn đóng.
- **Chỉ mục (Slide 14 Bài 6b):** `uq_m2_qt1_ban_dang_mo`, `idx_don_phuc_vu_trang_thai_mo`, `idx_don_phuc_vu_ban_ma_don`, `idx_chi_tiet_order_don_dot`, `idx_lich_su_ban_don_thoi_gian`.
- **4 Kiểm soát an toàn (Slide 14 Bài 6a):** *Tính chính xác* (validate Pydantic v2 + DB CHECK), *Tính an toàn* (JWT Bearer + RBAC + RLS), *Tính bí mật* (mật khẩu Quản lý băm PBKDF2 / Supabase Auth, truyền qua HTTPS), *Tính toàn vẹn* (QT1/QT2/QT3, Manager Override, log bất biến `lich_su_ban`).

### 4.4. Thiết kế Giao thức REST API Module 2 (`/api/v1/orders`)

| Method | Endpoint | Quyền (RBAC) | Chức năng |
| :---: | :--- | :--- | :--- |
| `GET` | `/api/v1/orders/health` | Public | Kiểm tra trạng thái sẵn sàng Module 2 |
| `GET` | `/api/v1/orders/menu-catalog` | Tất cả 4 vai trò | Lấy thực đơn + trạng thái còn/hết (QT2) cho màn hình gọi món |
| `GET` | `/api/v1/orders` | Tất cả 4 vai trò | Danh sách đơn đang mở / chờ thanh toán |
| `GET` | `/api/v1/orders/{don_id}` | Tất cả 4 vai trò | Chi tiết đơn kèm các đợt gọi, bàn gắn và tổng tạm tính |
| `GET` | `/api/v1/orders/{don_id}/summary` | `PHUC_VU`, `THU_NGAN`, `QUAN_LY` | Hợp đồng `IOrderService.get_open_order_summary` cho M4 |
| `GET` | `/api/v1/orders/{don_id}/history` | `PHUC_VU`, `THU_NGAN`, `QUAN_LY` | Nhật ký biến động bàn (`lich_su_ban`) |
| `POST` | `/api/v1/orders/open` | `PHUC_VU`, `QUAN_LY` | `2.1` Mở bàn & tiếp nhận khách (QT1) |
| `POST` | `/api/v1/orders/{don_id}/rounds` | `PHUC_VU`, `QUAN_LY` | `2.2` Gửi đợt gọi món mới (QT2, QT3, tách 2 trạm KDS) |
| `PATCH` | `/api/v1/orders/{don_id}/items/{chi_tiet_id}` | `PHUC_VU`, `QUAN_LY` | `2.3` Sửa số lượng/ghi chú món `CHO_CHE_BIEN` |
| `POST` | `/api/v1/orders/{don_id}/items/{chi_tiet_id}/cancel` | `PHUC_VU`, `QUAN_LY` | `2.3` Hủy món có kiểm soát (Inline Manager Override) |
| `PATCH` | `/api/v1/orders/{don_id}/items/{chi_tiet_id}/status` | `BEP_QUAY_BIA`, `QUAN_LY` | Đồng bộ tiến độ KDS (`DANG_LAM`, `DA_RA_MON`, `HET_MON`) |
| `POST` | `/api/v1/orders/{don_id}/transfer` | `PHUC_VU`, `QUAN_LY` | `2.4` Chuyển bàn |
| `POST` | `/api/v1/orders/{don_id}/merge` | `PHUC_VU`, `QUAN_LY` | `2.4` Gộp thêm bàn trống hoặc Gộp 2 đơn đang mở |
| `POST` | `/api/v1/orders/{don_id}/split` | `PHUC_VU`, `THU_NGAN`, `QUAN_LY` | `2.4` Tách bàn (`TACH_BAN`) / Tách đơn tại chỗ (`TACH_DON_TAI_CHO`) |
| `POST` | `/api/v1/orders/{don_id}/request-checkout` | `PHUC_VU`, `THU_NGAN`, `QUAN_LY` | Báo Thu ngân chuyển đơn & bàn sang `CHO_THANH_TOAN` |
| `POST` | `/api/v1/orders/{don_id}/close-paid` | `THU_NGAN`, `QUAN_LY` | Hợp đồng `IOrderService.close_order_as_paid` — trả bàn về `TRONG` |
