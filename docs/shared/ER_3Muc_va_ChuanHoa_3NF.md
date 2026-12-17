# PHÂN TÍCH DỮ LIỆU TOÀN CỤC: MÔ HÌNH ER 3 MỨC & CHUẨN HÓA CSDL 3NF (14 BẢNG)

- **Nhiệm vụ chung Gói C:** Nguyễn Hoàng Long — MSSV: `202418938` (Nhóm 11 — MI3120)
- **Phạm vi:** Chuẩn hóa dữ liệu toàn cục cho cả **4 phân hệ (14 bảng)** khớp tuyệt đối với `supabase/migrations/000_shared_enums.sql` → `004_m4_billing_reports.sql`.
- **Tài liệu & Sơ đồ đi kèm:**
  - Nguồn Draw.io 3 tab chỉnh sửa được: `docs/shared/ER_3Muc_ToanCuc_14Bang.drawio`
  - Nguồn DBML mở trên `dbdiagram.io`: `docs/shared/schema_14_bang.dbml`
  - Ảnh minh họa trực quan: `docs/shared/diagrams/ER_MoRong_ToanCuc.png`, `ER_KinhDien_ToanCuc.png`, `ER_HanChe_14Bang.png`

---

## CHƯƠNG 2 (TOÀN CỤC): MÔ HÌNH ER 3 MỨC (Bài 4)

### 2.1. Quy ước Mã hóa Đối tượng (5 Tiêu chuẩn chất lượng mã — Slide 4 Bài 4)

Mỗi thực thể trong hệ thống kết hợp **khóa chính kỹ thuật (`UUID v4`)** để bảo mật/phân tán trên Supabase và **mã nghiệp vụ hiển thị** phục vụ đọc nhanh trong vận hành nhà hàng bia hơi:

| Đối tượng | Loại mã hóa (Bài 4) | Quy ước định dạng & Ví dụ | Đáp ứng 5 tiêu chuẩn chất lượng mã |
| :--- | :--- | :--- | :--- |
| **Bàn** (`ban.so_ban`) | Mã hóa phân đoạn | `<Khu vực>-<STT>`: `SV-01`, `TN-02`, `VIP-01` | Không nhập nhằng (`UNIQUE`), ngắn 5–6 ký tự, gợi ý ngay khu vực, dễ mở rộng |
| **Món ăn** (`mon_an.ma_mon_code`) | Mã hóa phân đoạn | `M-<Nhóm><STT>`: `M-BIA01`, `M-DU01`, `M-NN02`, `M-BC01` | Gợi ý nhóm bia/đồ uống/đồ nhắm nhanh/món chính; dễ xen thêm món mới |
| **Đơn phục vụ** (`don_phuc_vu.ma_don_code`) | Mã hóa phân đoạn + liên tiếp | `DPV-YYYYMMDD-NNN` (VD: `DPV-20261217-001`) | Phân biệt ngày phục vụ, không trùng, hỗ trợ 999+ đơn/ngày |
| **Hóa đơn** (`hoa_don.so_hoa_don`) | Mã hóa phân đoạn + liên tiếp | `HD-YYYYMMDD-NNN` (VD: `HD-20261217-015`) | Đối soát thu ngân theo ca/ngày nhanh, không nhập nhằng |
| **Khóa kỹ thuật** (PK 14 bảng) | UUID ngẫu nhiên (`gen_random_uuid()`) | `UUID v4` (36 ký tự chuẩn RFC 4122) | Đảm bảo duy nhất toàn cục, không lộ quy mô dữ liệu |

---

### 2.2. Quá trình Biến đổi Mô hình ER 3 Mức (Từ Thực tế → CSDL Quan hệ)

#### Mức 1 — Mô hình ER Mở rộng (`ER_MoRong_ToanCuc.png`)
Mô tả trực tiếp thế giới thực của nhà hàng bia hơi gồm các kiểu thực thể, thuộc tính đa trị/phức hợp và kế thừa (ISA):
- **Thực thể tổng quát `Nhân viên` và 4 thực thể con (ISA):** `Nhân viên Phục vụ`, `Nhân viên Bếp / Quầy bia`, `Thu ngân`, `Quản lý`.
- **Thuộc tính đa trị:**
  - Trên `Đơn phục vụ`: `{Danh sách món gọi theo đợt}` (1 bàn ngồi 1,5–3 giờ gọi 3–6 đợt).
- **Thuộc tính phức hợp:**
  - Trên liên kết/thực thể gọi món: `{Thông tin duyệt hủy: Người duyệt, Lý do, Thời gian hủy}`.
  - Trên `Hóa đơn`: `{Chi tiết giảm giá: Loại giảm, Giá trị giảm, Tiền giảm}`, `{Chi tiết thuế: % VAT, Tiền VAT}`.
- **Liên kết nhiều–nhiều (`M–N`) & `1–1`:**
  - `Khách hàng` —(`Đặt`)— `Bàn` (`M–N` theo nhiều khung giờ).
  - `Đơn phục vụ` —(`Sử dụng`)— `Bàn` (`M–N`: 1 đơn gộp nhiều bàn; 1 bàn phục vụ nhiều đơn theo thời gian).
  - `Đơn phục vụ` —(`Gọi món`)— `Món ăn` (`M–N` có thuộc tính đợt gọi, số lượng, ghi chú).
  - `Đơn phục vụ` —(`Thanh toán`)— `Hóa đơn` (`1–1`).

#### Mức 2 — Mô hình ER Kinh điển (`ER_KinhDien_ToanCuc.png`)
Áp dụng **Quy tắc 1, 2, 3, 4.1** (Slides 10–11 Bài 4) để loại bỏ thuộc tính đa trị, thuộc tính phức hợp và thực thể con:
1. **Quy tắc 1 (Xử lý thuộc tính đa trị):** Tách `{Danh sách món gọi theo đợt}` trên `Đơn phục vụ` thành kiểu thực thể `Chi tiết order` (`dot_goi`, `so_luong`, `don_gia_tai_thoi_diem_goi`, `ghi_chu`, `trang_thai`), liên kết `1 — 0..*` với `Đơn phục vụ` và `0..* — 1` với `Món ăn`. Đồng thời tách `Phiếu chế biến` cho luồng điều phối KDS Quầy bia / Bếp nóng.
2. **Quy tắc 3 (Xử lý thuộc tính phức hợp):** Trải phẳng `{Thông tin duyệt hủy}` thành các thuộc tính sơ đẳng `nguoi_duyet_huy`, `ly_do_huy`, `thoi_gian_huy` trên `Chi tiết order`; trải phẳng `{Chi tiết giảm giá}` và `{Chi tiết thuế}` thành các cột sơ đẳng trên `Hóa đơn`.
3. **Quy tắc 4.1 (Xử lý thực thể con ISA):**
   - Gộp 4 thực thể con (`Phục vụ`, `Bếp / Quầy bia`, `Thu ngân`, `Quản lý`) lên thực thể cha `Nhân viên`, bổ sung thuộc tính phân loại `vai_tro` (`user_role`).
   - Gộp các loại sự kiện biến động bàn (`Mở bàn`, `Chuyển bàn`, `Gộp bàn`, `Tách bàn`, `Tách đơn`) thành 1 thực thể `Lịch sử bàn` kèm thuộc tính phân loại `loai_bien_dong`.

#### Mức 3 — Mô hình ER Hạn chế (`ER_HanChe_14Bang.png` & `schema_14_bang.dbml`)
Áp dụng **Quy tắc 5 & Quy tắc 6** (Slides 13–14 Bài 4) để mọi liên kết chỉ còn 2 ngôi `1–N`:
1. **Quy tắc 5 (Xử lý liên kết `1–1`):**
   - `Đơn phục vụ` (`1`) — `Hóa đơn` (`0..1`): giữ liên kết qua khóa ngoại `hoa_don.ma_don UNIQUE REFERENCES don_phuc_vu(ma_don)` (không gộp 2 bảng vì vòng đời nghiệp vụ và quyền truy cập khác nhau: đơn mở liên tục bởi Phục vụ, hóa đơn chỉ sinh lúc Thu ngân chốt tiền).
   - `Chi tiết order` (`1`) — `Phiếu chế biến` (`1`): đặt `phieu_che_bien.ma_chi_tiet UNIQUE REFERENCES chi_tiet_order(ma_chi_tiet)` để vừa thỏa `1–1`, vừa bảo đảm idempotency khi gọi KDS.
2. **Quy tắc 6 (Thực thể hóa liên kết `M–N`):**
   - `Đơn phục vụ` — `Bàn` (`M–N`) → thực thể hóa thành `don_phuc_vu_ban` (`ma_don`, `ma_ban`, `la_ban_chinh`, `dang_phuc_vu`, kết hợp partial unique index `uq_m2_qt1_ban_dang_mo` thực thi **QT1**).
   - `Khách hàng` — `Bàn` (`M–N` đặt trước theo thời gian) → thực thể hóa thành `dat_ban` (`ma_kh`, `ma_ban`, `thoi_gian_den`, `so_khach`, `trang_thai`).
   - `Đơn phục vụ` — `Món ăn` (`M–N`) → đã có thực thể trung gian `chi_tiet_order` (`ma_don`, `ma_mon`, `dot_goi`).
- **Kết quả:** Đạt trọn vẹn **14 bảng**, chỉ tồn tại liên kết 2 ngôi `1–N` và `1–1` ràng buộc `UNIQUE`.

---

## CHƯƠNG 4 (MỤC 4.2 TOÀN CỤC): CHỨNG MINH CHUẨN HÓA 3NF & PHI CHUẨN CÓ CHỦ ĐÍCH (Bài 6b)

### 4.1. Chứng minh 1NF → 2NF → 3NF cho toàn bộ 14 bảng (Slides 6–8 Bài 6b)

> Nhắc lại định nghĩa chuẩn Slide 8 Bài 6b: **1NF** = mọi miền thuộc tính là đơn trị; **2NF** = 1NF và mọi thuộc tính không khóa phụ thuộc hàm sơ đẳng vào khóa; **3NF** = 2NF và mọi thuộc tính không khóa phụ thuộc hàm trực tiếp (không bắc cầu) vào khóa.

| STT | Tên bảng (Module) | Khóa chính (PK) | Phụ thuộc hàm sơ đẳng & trực tiếp tiêu biểu | Chuẩn đạt được |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `nhan_vien` (M1) | `ma_nv` | `ma_nv → {auth_user_id, ho_ten, ten_dang_nhap, vai_tro, so_dien_thoai, trang_thai}` | **3NF** |
| 2 | `khu_vuc` (M1) | `ma_khu_vuc` | `ma_khu_vuc → {ten_khu_vuc, mo_ta, thu_tu}` | **3NF** |
| 3 | `ban` (M1) | `ma_ban` | `ma_ban → {so_ban, suc_chua, trang_thai, ma_khu_vuc, ghi_chu}` (`ten_khu_vuc` tách về `khu_vuc`) | **3NF** |
| 4 | `khach_hang` (M1) | `ma_kh` | `ma_kh → {ten_kh, so_dien_thoai, ghi_chu}` | **3NF** |
| 5 | `dat_ban` (M1) | `ma_dat_ban` | `ma_dat_ban → {ma_ban, ma_kh, ma_nv, thoi_gian_den, so_khach, trang_thai}` | **3NF** |
| 6 | `don_phuc_vu` (M2) | `ma_don` | `ma_don → {ma_don_code, ma_nv, ma_dat_ban, so_khach, dot_hien_tai, trang_thai, don_goc_id, don_gop_vao_id}` | **3NF** |
| 7 | `don_phuc_vu_ban` (M2) | `ma_don_ban` | `ma_don_ban → {ma_don, ma_ban, la_ban_chinh, dang_phuc_vu, thoi_gian_gan, thoi_gian_roi}` | **3NF** |
| 8 | `chi_tiet_order` (M2) | `ma_chi_tiet` | `ma_chi_tiet → {ma_don, ma_mon, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, trang_thai, nguoi_duyet_huy, ly_do_huy}` *(kèm cột snapshot QT3 bên dưới)* | **3NF*** |
| 9 | `lich_su_ban` (M2) | `ma_lich_su` | `ma_lich_su → {loai_bien_dong, ma_don_nguon, ma_don_dich, ma_ban_nguon, ma_ban_dich, nguoi_thuc_hien, thoi_gian}` | **3NF** |
| 10 | `danh_muc_mon` (M3) | `ma_danh_muc` | `ma_danh_muc → {ten_danh_muc, tram_che_bien, thu_tu, trang_thai}` | **3NF** |
| 11 | `mon_an` (M3) | `ma_mon` | `ma_mon → {ma_mon_code, ten_mon, ma_danh_muc, don_vi_tinh, don_gia, con_mon, so_luong_con_lai}` (`tram_che_bien` tách về `danh_muc_mon`) | **3NF** |
| 12 | `phieu_che_bien` (M3) | `ma_phieu` | `ma_phieu → {ma_don, ma_chi_tiet, ma_mon, dot_goi, so_luong, ghi_chu, trang_thai, nguoi_xu_ly}` *(kèm snapshot `so_ban`, `tram_che_bien`)* | **3NF*** |
| 13 | `ca_lam_viec` (M4) | `ma_ca` | `ma_ca → {ma_nv, bat_dau, ket_thuc, tien_dau_ca, tien_thuc_te, ghi_chu}` *(kèm `ten_thu_ngan` snapshot)* | **3NF*** |
| 14 | `hoa_don` (M4) | `ma_hoa_don` | `ma_hoa_don → {so_hoa_don, ma_don, ma_ca, ma_nv, ma_ban, thoi_gian, phuong_thuc, tien_mon, loai_giam_gia, gia_tri_giam, vat_phan_tram, tien_khach_dua}` *(kèm cột tính sẵn & `don_snapshot`)* | **3NF*** |

*(Ghi chú: Cả 14 bảng dùng khóa đơn `UUID`, thuộc tính đơn trị nên mặc định thỏa 1NF & 2NF. Những bảng đánh dấu `3NF*` có các cột **Phi chuẩn hóa có chủ đích** được giải trình chuẩn Slide 13 Bài 6b ngay dưới đây.)*

---

### 4.2. Giải trình Phi chuẩn hóa Có chủ đích (Slide 13 Bài 6b)

Theo Slide 13 Bài 6b: *"Thiết kế là sự thỏa hiệp giữa logic thuần và điều kiện vật lý — lưu trữ dữ liệu bất biến lịch sử hoặc tối ưu tốc độ truy vấn"*. Các cột dư thừa có chủ đích trong thiết kế 14 bảng **không phải lỗi thiết kế**, mà phục vụ đúng quy tắc nghiệp vụ bất biến:

| Bảng | Cột phi chuẩn có chủ đích | Lý do nghiệp vụ & Tối ưu vật lý | Vì sao không gây dị thường cập nhật? |
| :--- | :--- | :--- | :--- |
| `chi_tiet_order` (M2) | `don_gia_tai_thoi_diem_goi`, `ten_mon_snapshot`, `don_vi_tinh_snapshot`, `tram_che_bien` | **QT3:** Nếu Quản lý đổi giá hoặc đổi tên/nhóm món lúc 20h, các bàn đang uống từ 18h **tuyệt đối không** bị nhảy giá hóa đơn. | Đây là ảnh chụp (snapshot) tại thời điểm gọi món; khi `mon_an` đổi giá, dữ liệu cũ **cố ý không cập nhật theo**. |
| `chi_tiet_order` (M2) | `thanh_tien` | Cột sinh tự động `GENERATED ALWAYS AS (so_luong * don_gia_tai_thoi_diem_goi) STORED` giúp tổng hợp bill nhanh. | Hệ quản trị PostgreSQL tự tính toán lại khi `so_luong` đổi, bất khả xâm phạm dị thường. |
| `phieu_che_bien` (M3) | `so_ban`, `tram_che_bien` | Màn hình KDS Quầy bia / Bếp cần đọc tức thời số bàn & trạm mà không phải JOIN 3 bảng (`don_phuc_vu_ban → ban`, `mon_an → danh_muc_mon`); giữ lịch sử phiếu đã in dù món đổi danh mục. | Chỉ đồng bộ `so_ban` trên phiếu `CHO_CHE_BIEN` khi có biến động chuyển bàn. |
| `ca_lam_viec`, `hoa_don` (M4) | `ten_thu_ngan`, `sau_giam_gia`, `tien_vat`, `tong_thanh_toan`, `tien_thua`, `don_snapshot` | Hóa đơn tài chính & biên bản chốt ca phải bất biến (`immutable`) khi nhân viên đổi tên/nghỉ việc hoặc đơn gốc thay đổi; `CHECK` constraint khóa cứng công thức tính trên mọi bộ. | Bản ghi `hoa_don` là chứng từ khóa cứng (`trang_thai = 'DA_THANH_TOAN'`), không sửa sau khi xuất. |
