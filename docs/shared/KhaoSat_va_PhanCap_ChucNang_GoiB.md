# CHƯƠNG 1 (PHẦN CHUNG GÓI B): KHẢO SÁT HIỆN TRẠNG, ĐẶC THÙ NGHIỆP VỤ, PHÂN CẤP CHỨC NĂNG & BẢNG THUẬT NGỮ

- **Học phần:** Phân tích Thiết kế Hệ thống (MI3120 — Khoa Toán - Tin, ĐH Bách Khoa Hà Nội)
- **Đề tài:** Phân tích, thiết kế và xây dựng hệ thống thông tin quản lý phục vụ bàn tại một nhà hàng bia hơi
- **Nhóm thực hiện:** Nhóm 11 — Phụ trách phần chung Chương 1: **Nguyễn Công Huy (MSSV: 202418914 — Gói B)**
- **Sơ đồ chỉnh sửa trực tiếp đi kèm (Draw.io):**
  - Cây phân cấp chức năng 3 cấp: `docs/shared/BFD_PhanCap_ChucNang_3Cap.drawio`
  - Biểu đồ Use Case tổng hợp (4 phân hệ): `docs/shared/UseCase_TongQuat_Nhom11.drawio`
  - Biểu đồ Lớp phân tích & thiết kế tổng hợp (4 phân hệ): `docs/shared/Class_TongHop_Nhom11.drawio`

---

## 1.1. Đặt vấn đề & Khảo sát các Hệ thống Hiện có (Bài 1, Bài 2)

### 1.1.1. Đặt vấn đề & Phê phán hiện trạng (4 nhóm tiêu chí — Slide 12 Bài 2)
Tại phần lớn các nhà hàng bia hơi truyền thống quy mô vừa và lớn (30–80 bàn, chia khu vực Sân vườn, Trong nhà, Phòng VIP), công tác phục vụ bàn hiện vẫn vận hành chủ yếu bằng giấy order viết tay, bộ đàm hoặc sổ ghi chép rời rạc. Áp dụng 4 nhóm tiêu chí phê phán hiện trạng (Slide 12 Bài 2):

1. **Sự thiếu vắng:** Thiếu cơ chế theo dõi trạng thái từng món theo từng đợt gọi; thiếu liên kết trực tiếp giữa bàn phục vụ với Quầy rót bia và Bếp nóng; thiếu nhật ký truy vết khi chuyển/gộp/tách bàn và hủy món.
2. **Sự kém hiệu lực:** Giờ cao điểm (17h–22h), giấy order dễ bị thất lạc, kẹp chung phiếu bia với phiếu món nấu làm chậm tốc độ rót bia (đáng lẽ < 2 phút); bàn đặt trước quá 15 phút không tự giải phóng gây mất khách vãng lai.
3. **Sự tốn kém:** Tốn nhân lực chạy đi chạy lại đối chiếu phiếu giữa bàn – bếp – thu ngân; thất thoát doanh thu do nhân viên tự ý hủy món đã bưng ra hoặc ghi sai đơn giá sau khi cập nhật thực đơn.
4. **Các yêu cầu nảy sinh:** Chủ nhà hàng cần chốt ca minh bạch theo tiền mặt / QR, tách tỷ trọng doanh thu Bia và Đồ nhắm, và kiểm soát chặt món hết hàng trong ca.

### 1.1.2. Khảo sát & Đối chiếu 4 Phần mềm F&B Phổ biến tại Việt Nam

| Phần mềm | Điểm mạnh nổi bật | Hạn chế khi áp dụng cho quán bia hơi vừa/lớn | Điểm Nhóm 11 kế thừa & điều chỉnh |
| :--- | :--- | :--- | :--- |
| **iPOS.vn** | Chuyên sâu F&B; sơ đồ bàn trực quan theo khu vực; xử lý tốt gọi món nhiều lượt, gộp/chuyển/tách bàn; tách phiếu in Bếp & Quầy bar. | Chi phí bản quyền và phần cứng POS cao; nhiều phân hệ phức tạp vượt nhu cầu quản lý phục vụ bàn. | Kế thừa sơ đồ bàn theo khu vực, gọi món nhiều đợt, gộp/chuyển/tách bàn và tách luồng Quầy bia (`QUAY_BIA`) – Bếp nóng (`BEP_NONG`). |
| **MISA CukCuk** | Quy trình chặt chẽ, ổn định; hỗ trợ tốt trên tablet/điện thoại; quản lý trạng thái từng món (đang làm / đã lên) và tách hóa đơn mượt. | Giao diện nhiều thông tin, nhân viên thời vụ quán bia hơi cần thời gian làm quen khi vào giờ cao điểm. | Kế thừa theo dõi trạng thái từng món (`CHO_CHE_BIEN` → `DANG_LAM` → `DA_RA_MON`) để phục vụ báo khách kịp thời và tách hóa đơn. |
| **Sapo FnB** | Tốc độ order trên di động nhanh, ít thao tác chạm; lưu lịch sử gọi món chi tiết theo từng mốc thời gian để đối chiếu bill. | Thiên mạnh về bán mang về / delivery, phần điều phối đặc thù tại bàn nhậu ít tùy biến sâu. | Kế thừa giao diện gọi món ít chạm và lưu lịch sử gọi món theo từng đợt (`dot_goi`) kèm mốc thời gian. |
| **KiotViet (F&B)** | Đơn giản, rất dễ dùng với nhân viên mới; chi phí thấp; đủ các chức năng cơ bản (bàn, order, thanh toán, báo cáo). | Xử lý tình huống phức tạp giờ cao điểm (tách bill nhiều nhóm nhỏ, kiểm soát hủy món gian lận) còn đơn giản. | Kế thừa tính đơn giản, dễ dùng và bổ sung ràng buộc kiểm soát hủy món có duyệt Quản lý (Inline Manager Override) + chốt ca chặt chẽ. |

### 1.1.3. Đánh giá Tính khả thi (3 mặt — Slide 16 Bài 2)
- **Khả thi về nghiệp vụ:** Quy trình bám sát thực tế phục vụ nhà hàng bia hơi (kế thừa quy trình phục vụ nhà hàng 16 bước trong Slide 5 Bài 2), nhân viên chỉ cần điện thoại/tablet có trình duyệt web để thao tác.
- **Khả thi về kỹ thuật:** Kiến trúc Web Client-Server phân tầng dùng Next.js (TypeScript/Tailwind), Python FastAPI và Supabase (PostgreSQL 16 + Auth + Realtime) gọn nhẹ, triển khai nhanh, có chế độ chạy thử local SQLite độc lập.
- **Khả thi về kinh tế:** Sử dụng hoàn toàn mã nguồn mở và gói miễn phí Supabase/Vercel, không cần mua thiết bị POS chuyên dụng đắt đỏ.

---

## 1.2. Đặc thù Nghiệp vụ Nhà hàng Bia hơi, Tác nhân & Quy tắc Quản lý

### 1.2.1. Năm Đặc thù Nghiệp vụ Nhà hàng Bia hơi
1. **Gọi món liên tục nhiều đợt:** Mỗi bàn ngồi lâu (1,5–3 tiếng) và gọi bia/đồ nhắm thành 3–6 đợt; hệ thống lưu rõ số đợt (`dot_goi`) và thời điểm gọi để khách dễ đối chiếu khi tính tiền.
2. **Tách biệt 2 trạm chế biến — Quầy rót bia (`QUAY_BIA`) & Bếp nóng (`BEP_NONG`):** Bia hơi (cốc, bình, tháp) ra cực nhanh (< 2 phút, hỗ trợ 1 chạm trên KDS Quầy bia), trong khi đồ nhắm (xào, nướng, lẩu) nấu lâu hơn (10–20 phút) và hay kèm ghi chú bếp (*ít cay, không hành, ra sau*).
3. **Biến động bàn cao vào giờ cao điểm (17h–22h):** Khách đi thêm người cần gộp thêm bàn hoặc gộp 2 đơn mở; trời mưa từ Sân vườn cần chuyển vào Trong nhà; một vài người về sớm cần tách bàn hoặc tách một phần món thanh toán riêng tại chỗ.
4. **Kiểm soát hủy món & chống thất thoát:** Phục vụ chỉ được tự sửa/hủy món khi còn ở trạng thái `CHO_CHE_BIEN`; khi món đã `DANG_LAM` hoặc `DA_RA_MON`, bắt buộc Quản lý xác thực trực tiếp tại chỗ (*Inline Manager Override*) kèm lý do hủy và lưu vết đầy đủ.
5. **Đối soát theo ca làm việc:** Cuối ca trưa/tối, Thu ngân & Quản lý chốt rõ tiền đầu ca, tiền mặt, chuyển khoản QR, đơn hủy/giảm giá và tỷ trọng doanh thu Bia vs Đồ nhắm.

### 1.2.2. Kế thừa Quy trình Phục vụ Nhà hàng 16 Bước (Slide 5 Bài 2)
Hệ thống số hóa trọn vẹn chuỗi nghiệp vụ từ quy trình phục vụ nhà hàng 16 bước kinh điển:
- *Bước 1 (Đón khách, xếp bàn)* → **Phân hệ 1** (Sơ đồ bàn, Đặt bàn 15 phút) & **Phân hệ 2** (`2.1 Mở bàn`).
- *Bước 2–4 (Trình thực đơn, gọi đồ uống trước, ghi nhận order xác nhận)* → **Phân hệ 2** (`2.2 Gọi món Đợt 1` tách `QUAY_BIA` trước, `BEP_NONG` sau).
- *Bước 5–10 (Kiểm tra món ra bàn, quan sát gọi bổ sung nhiều đợt / món sau)* → **Phân hệ 3** (KDS 2 trạm) & **Phân hệ 2** (`2.2 Gọi Đợt 2, 3...`, `2.3 Sửa/Hủy món`, `2.4 Chuyển/Gộp/Tách bàn`).
- *Bước 11–16 (Báo thu ngân chuẩn bị, tạm tính, thanh toán, giải phóng bàn, tiễn khách)* → **Phân hệ 2** (`Báo Thu ngân`) & **Phân hệ 4** (Tạm tính, Hóa đơn, Chốt ca).

### 1.2.3. Bốn Tác nhân (Vai trò RBAC — `user_role`)
1. **Nhân viên Phục vụ (`PHUC_VU`):** Đón khách, xếp bàn, quản lý đặt bàn, mở bàn, gọi món nhiều đợt, sửa/hủy món chưa chế biến, chuyển/gộp/tách bàn, báo Thu ngân tạm tính.
2. **Nhân viên Bếp / Quầy bia (`BEP_QUAY_BIA`):** Xem hàng đợi KDS riêng theo trạm (`QUAY_BIA` hoặc `BEP_NONG`), cập nhật trạng thái món (`DANG_LAM` → `DA_RA_MON`), báo hết món (`HET_MON`).
3. **Thu ngân (`THU_NGAN`):** Xem đơn chờ thanh toán, áp dụng giảm giá/VAT, thu Tiền mặt hoặc Chuyển khoản QR, xuất hóa đơn, giải phóng bàn về `TRONG`, mở/chốt ca làm việc.
4. **Quản lý (`QUAN_LY`):** Quản lý nhân viên & phân quyền, sơ đồ khu vực/bàn, thực đơn & giá bán, duyệt hủy món đã chế biến/đã ra bàn (*Manager Override*), xem báo cáo doanh thu.

### 1.2.4. Bốn Quy tắc Quản lý Cốt lõi (`QT1`–`QT4`)
- **QT1:** Một bàn vật lý tại một thời điểm chỉ thuộc tối đa 1 đơn phục vụ đang mở *(cưỡng chế bằng partial unique index `uq_m2_qt1_ban_dang_mo` trên `don_phuc_vu_ban(ma_ban) WHERE dang_phuc_vu = TRUE`)*.
- **QT2:** Món đã đánh dấu Hết món (`con_mon = FALSE` hoặc `so_luong_con_lai = 0`) thì màn hình gọi món không cho chọn thêm.
- **QT3:** Đơn giá món trên `chi_tiet_order` được lưu cố định tại thời điểm gọi (`don_gia_tai_thoi_diem_goi`) để không sai lệch hóa đơn khi Quản lý cập nhật giá menu.
- **QT4:** Chỉ được đóng ca khi không còn bàn nào ở trạng thái chờ thanh toán dở dang thuộc ca đó (hoặc có bàn giao ca rõ ràng).

---

## 1.3. Cây Phân cấp Chức năng 3 Cấp (BFD) & Bảng Thuật ngữ (Glossary)

### 1.3.1. Cây Phân cấp Chức năng Hệ thống (3 Cấp)
*(File vẽ chỉnh sửa trực tiếp: `docs/shared/BFD_PhanCap_ChucNang_3Cap.drawio`)*

```text
0. HỆ THỐNG QUẢN LÝ PHỤC VỤ BÀN NHÀ HÀNG BIA HƠI
├── 1. QUẢN LÝ KHU VỰC, BÀN & ĐẶT BÀN (Phân hệ 1 — Gói A)
│   ├── 1.1. Quản lý tài khoản & phân quyền (Đăng nhập, Đăng xuất, RBAC 4 vai trò)
│   ├── 1.2. Quản lý nhân viên (Thêm, sửa, khóa tài khoản, gán vai trò)
│   ├── 1.3. Quản lý khu vực & sơ đồ bàn (Sân vườn, Trong nhà, VIP; trạng thái bàn)
│   └── 1.4. Quản lý đặt bàn trước (Tiếp nhận đặt bàn, kiểm tra trùng giờ, giữ bàn 15p, nhận bàn)
├── 2. QUẢN LÝ PHỤC VỤ TẠI BÀN & GỌI MÓN (Phân hệ 2 — Gói B)
│   ├── 2.1. Mở bàn & Tiếp nhận khách (Mở đơn phục vụ mới, gắn 1 hoặc nhiều bàn, ghi số khách)
│   ├── 2.2. Ghi nhận gọi món theo đợt (Chọn món, ghi chú bếp, gửi Đợt 1/2/3..., tách Quầy bia & Bếp nóng)
│   ├── 2.3. Điều chỉnh & Hủy món có kiểm soát (Sửa/hủy khi chưa làm; Manager Override khi đang làm/đã ra)
│   └── 2.4. Xử lý biến động bàn (Chuyển bàn, Gộp bàn/đơn, Tách bàn / Tách đơn thanh toán tại chỗ)
├── 3. QUẢN LÝ THỰC ĐƠN & ĐIỀU PHỐI BẾP / QUẦY BIA (Phân hệ 3 — Gói C)
│   ├── 3.1. Quản lý danh mục & thực đơn (Nhóm Bia/Đồ uống vs Đồ nhắm; CRUD món, giá > 0)
│   ├── 3.2. Cập nhật tình trạng món (Còn món / Hết món tức thời QT2, tồn theo suất)
│   ├── 3.3. Điều phối Quầy rót bia (Nhận phiếu bia theo đợt, 1 chạm Đã ra món)
│   └── 3.4. Điều phối Bếp nóng (Nhận phiếu món ăn + ghi chú, Đang nấu → Đã ra món / Hết món)
└── 4. QUẢN LÝ THANH TOÁN & BÁO CÁO THỐNG KÊ (Phân hệ 4 — Gói D)
    ├── 4.1. Tạm tính & Kiểm tra đơn (Tổng hợp các đợt gọi, phiếu tạm tính cho khách đối chiếu)
    ├── 4.2. Thanh toán & Xuất hóa đơn (Giảm giá/VAT, Tiền mặt hoặc QR, giải phóng bàn về TRONG)
    ├── 4.3. Quản lý ca làm việc (Mở ca, Chốt ca đối soát tiền mặt/QR/đơn hủy theo QT4)
    └── 4.4. Thống kê & Báo cáo (Doanh thu theo ca/ngày/tháng, Top món bán chạy, Tỷ trọng Bia/Đồ nhắm)
```

### 1.3.2. Bảng Thuật ngữ Nghiệp vụ — Glossary (Chuẩn Slide 9 Bài 7)

| STT | Thuật ngữ | Ký hiệu / Tên hệ thống | Định nghĩa trong phạm vi Nhà hàng Bia hơi |
| :---: | :--- | :--- | :--- |
| 1 | **Đơn phục vụ** | `don_phuc_vu` / `DonPhucVu` | Bản ghi quản lý trọn vẹn 1 phiên phục vụ khách tại một bàn hoặc cụm bàn ghép, từ lúc mở bàn đến lúc thanh toán xong. |
| 2 | **Đợt gọi món** | `dot_goi` (`1, 2, 3...`) | Mỗi lần nhân viên phục vụ chốt danh sách món mới và gửi xuống Quầy bia/Bếp nóng trong cùng một đơn phục vụ. |
| 3 | **Chi tiết order** | `chi_tiet_order` / `ChiTietOrder` | Một dòng món cụ thể thuộc một đợt gọi, lưu số lượng, ghi chú bếp, trạng thái KDS và đơn giá cố định tại thời điểm gọi (QT3). |
| 4 | **Trạm chế biến** | `station_type` (`QUAY_BIA`, `BEP_NONG`) | Bộ phận tiếp nhận phiếu chế biến tương ứng theo danh mục món: Quầy rót bia ra nhanh và Bếp nóng nấu đồ nhắm. |
| 5 | **Phiếu chế biến (KDS)** | `phieu_che_bien` / `PhieuCheBien` | Phiếu hiển thị trên màn hình Bếp/Quầy bia tương ứng 1-1 với mỗi `chi_tiet_order` khi gửi đợt gọi món. |
| 6 | **Duyệt hủy tại chỗ** | Inline Manager Override | Cơ chế bật hộp thoại yêu cầu Quản lý xác thực tài khoản/mật khẩu + nhập lý do ngay tại màn hình Phục vụ khi hủy món đang làm hoặc đã ra bàn. |
| 7 | **Gộp bàn / Gộp đơn** | `GOP_BAN` | Thao tác ghép thêm bàn trống vào đơn hiện tại, hoặc nhập toàn bộ món & bàn của 2 đơn đang mở thành 1 đơn chung (đơn bị gộp sang `DA_HUY` kèm `don_gop_vao_id`). |
| 8 | **Tách đơn tại chỗ** | `TACH_DON` (`don_goc_id`) | Tạo đơn con ở trạng thái `CHO_THANH_TOAN` chứa một phần món cho nhóm khách về sớm thanh toán riêng mà không chiếm bàn vật lý (tuân thủ QT1). |
| 9 | **Lịch sử biến động bàn** | `lich_su_ban` / `LichSuBan` | Nhật ký truy vết toàn bộ sự kiện Mở, Chuyển, Gộp, Tách, Báo thanh toán và Đóng đơn kèm nhân viên và mốc thời gian. |
| 10 | **Chốt ca** | `ca_lam_viec` / `CaLamViec` | Thao tác đối soát tiền đầu ca, tiền mặt thực tế, chuyển khoản QR và đóng ca làm việc khi đã xử lý hết bàn chờ thanh toán (QT4). |
