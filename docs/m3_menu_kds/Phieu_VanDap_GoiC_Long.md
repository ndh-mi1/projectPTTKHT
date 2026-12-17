# Phiếu Chuẩn bị Vấn đáp & Đóng gói Portfolio — Gói C (Nguyễn Hoàng Long — 202418938)

## 1. Bản đồ Breakpoint (Bắt buộc thuộc vị trí)

| Tình huống giảng viên hỏi | File | Tên hàm / Lớp | Dòng (~) | Giải thích luồng xử lý |
| :--- | :--- | :--- | :---: | :--- |
| Hợp đồng kiểm tra món & chặn hết món (QT2) | `backend/app/modules/m3_menu_kds/service.py` | `M3MenuKdsService.get_menu_item_snapshot` | 239 | Đọc món từ Repo; nếu `con_mon == False` hoặc `so_luong_con_lai == 0` trả `409 Conflict` theo QT2. |
| Tách phiếu 2 trạm, Idempotent & trừ tồn ca | `backend/app/modules/m3_menu_kds/service.py` | `M3MenuKdsService.dispatch_order_items` | 263 | Kiểm tra trùng `ma_chi_tiet` (idempotent), kiểm tra & trừ `so_luong_con_lai`, tự đẩy phiếu sang `QUAY_BIA` hoặc `BEP_NONG`. |
| Máy trạng thái KDS (1 chạm vs 2 bước) & Báo hết | `backend/app/modules/m3_menu_kds/service.py` | `M3MenuKdsService.update_ticket_status` | 333 | Tra bảng `_STATION_TRANSITIONS`; `QUAY_BIA` cho phép 1 chạm `CHO_CHE_BIEN → DA_RA_MON`, `BEP_NONG` bắt buộc qua `DANG_LAM`; khi `HET_MON` khóa `con_mon = FALSE` và đồng bộ M2. |
| Bảo vệ RBAC tầng API (Bếp chỉ đổi trạng thái món) | `backend/app/modules/m3_menu_kds/router.py` | `patch_menu_item_availability` / `update_kds_ticket_status` | 145 / 197 | Dùng `require_roles` tách quyền: `BEP_QUAY_BIA` bật/tắt `con_mon` ở `/availability` nhưng bị chặn `403` nếu gọi `PATCH /menu/items/{id}` sửa giá. |
| Ràng buộc động QT2 & Gắn FK có điều kiện tại DB | `supabase/migrations/003_m3_menu_kds.sql` | `fn_m3_mark_item_out_of_stock` / `fn_m3_attach_m2_fks` | 116 / 60 | Trigger PostgreSQL tự khóa `mon_an.con_mon = FALSE` khi có phiếu `HET_MON`; `fn_m3_attach_m2_fks` gắn FK sang M2 sau khi `002` chạy xong. |

---

## 2. Kịch bản Live Extension (Chứng minh Open/Closed Principle)
- **Đề bài giả lập:** Nhà hàng mở thêm khu vực **Quầy Lẩu / Nướng riêng (`QUAY_LAU`)** với luồng trạng thái riêng (hoặc đổi cách lưu trữ sang Postgres SQLAlchemy trực tiếp).
- **Các bước demo trực tiếp (< 3 phút, không phá logic điều phối lõi):**
  1. **Mở rộng trạm chế biến:** Thêm giá trị enum vào `StationType` và thêm 1 entry cấu hình vào dictionary `_STATION_TRANSITIONS` (`service.py` dòng 28–38) — toàn bộ hàm `update_ticket_status` và `dispatch_order_items` tự hoạt động mà không cần sửa `if/else` rải rác.
  2. **Mở rộng tầng lưu trữ (DIP):** Tạo lớp `SqlAlchemyM3Repository` triển khai đúng Protocol `IMenuKdsRepository` (`repository.py` dòng 10), truyền vào `M3MenuKdsService(repo=...)` mà không sửa bất kỳ dòng nghiệp vụ nào trong `service.py`.
  3. Chạy `python -m pytest tests/test_m3_menu_kds.py -v` xác nhận `5/5 PASS`.

---

## 3. Kịch bản Fault Injection (Chứng minh khả năng bắt lỗi)
1. **Chặn món giá 0đ (chống spam/abuse):**
   - *Cấy lỗi:* Gọi `POST /api/v1/menu/items` với `don_gia: 0`.
   - *Phản ứng:* Pydantic (`Field(gt=0)`) chặn ngay `422 Unprocessable Entity`; ở tầng DB có `CHECK (don_gia > 0)`.
2. **Nhảy cóc trạng thái Bếp nóng:**
   - *Cấy lỗi:* Trên phiếu thuộc `BEP_NONG` đang `CHO_CHE_BIEN`, gọi `PATCH /api/v1/kds/tickets/{ma_phieu}/status` với `{"trang_thai": "DA_RA_MON"}`.
   - *Phản ứng:* `update_ticket_status` tra `_STATION_TRANSITIONS[BEP_NONG]` và trả `409 Conflict` (không đổi dữ liệu).
3. **Gọi món đã báo hết (QT2):**
   - *Cấy lỗi:* Bếp chuyển 1 phiếu sang `HET_MON`, ngay sau đó Phục vụ gọi thêm món đó qua M2.
   - *Phản ứng:* `get_menu_item_snapshot` ném `409 Conflict` (`Vi phạm QT2`), trong khi phiếu `CHO_CHE_BIEN` của bàn khác vẫn còn nguyên kèm `mon_da_het = true`.

---

## 4. Phân bổ Thời lượng Thuyết trình Nhóm (12 phút)
- `00:00 – 02:30`: Giới thiệu bài toán nhà hàng bia hơi (5 đặc thù), Khảo sát 4 phần mềm & Cây phân cấp 3 cấp (**Gói B**).
- `02:30 – 05:30`: Kiến trúc phân tầng Next.js + FastAPI + Supabase, Quy trình RUP, Phân hệ 1 & Demo mở/đặt bàn (**Gói A**).
- `05:30 – 08:30`: Phân hệ 2 (Mở bàn, Gọi món nhiều đợt, Chuyển/Gộp/Tách bàn, Hủy món Manager Override) (**Gói B**).
- `08:30 – 10:30`: **Phân hệ 3 & CSDL toàn cục (`Gói C — Long`):** Giải trình ER 3 mức → 3NF 14 bảng & Phi chuẩn QT3; Demo KDS tách 2 trạm (`QUAY_BIA` 1 chạm vs `BEP_NONG`), Báo hết món QT2 & kết quả **`74/74 PASS`** (`5` suites) + `PT-01..PT-04`.
- `10:30 – 12:00`: Phân hệ 4 (Thu ngân, Hóa đơn QR/Tiền mặt, Chốt ca, Báo cáo) & Tổng kết (**Gói D**).

---

## 5. Đóng gói Portfolio / CV & 5 Câu hỏi Phỏng vấn Xoáy sâu (Project Focus Coach)

### Gợi ý 3 gạch đầu dòng đưa vào CV (định hướng QA Kỹ thuật / Technical BA / BrSE)
- **Phân tích & Thiết kế CSDL 3NF (14 bảng):** Thực hiện biến đổi ER 3 mức (Mở rộng → Kinh điển → Hạn chế) và chuẩn hóa 3NF cho hệ thống POS nhà hàng bia hơi; phân tách rõ vùng phi chuẩn có chủ đích (price-snapshot & KDS routing) để ngăn dị thường hóa đơn.
- **Đặc tả & Thiết kế Giao thức Liên module (Contract-First):** Chốt đặc tả Use Case (9 mục), State Machine tách 2 trạm (`QUAY_BIA` 1 chạm vs `BEP_NONG`), và interface `IMenuKdsService` đảm bảo tính idempotent theo `ma_chi_tiet` khi tích hợp giữa 4 nhóm phát triển song song.
- **Kiểm thử Tự động & Điều kiện biên (`pytest`):** Xây dựng bộ test tích hợp offline (`SQLite` + FastAPI `TestClient`, **`5/5 PASS`** cho M3 nằm trong **`74/74 PASS`** toàn hệ thống 5 suites), phủ các ca biên RBAC (`401`/`403`), chặn giá `<= 0đ`, trừ tồn kho tự khóa ở `0` và đồng bộ trạng thái chéo M2 ↔ M3.

### Lưu ý giới hạn tích hợp khi vấn đáp (`docs/shared/BugLog.md`)
- **`INT-01`:** Trong `m2_orders_service/router.py`, `M2OrderService` mặc định khởi tạo `M2MenuKdsAdapter` nội bộ; khi chạy kiểm thử tích hợp M2 ↔ M3 truyền `menu_kds_service=m3_service` thì luồng tách trạm & đồng bộ `DA_RA_MON` / `HET_MON` chạy thông suốt 100%.
- **`INT-02`:** Ở chế độ local demo, M4 sử dụng `MockBillingRepository` trong bộ nhớ tách biệt với file SQLite `bia_hoi_m1_local.db` của M1–M3 (`data_source: "mock"`).

### 5 Câu hỏi Phỏng vấn / Vấn đáp "Xoáy sâu" (Tự kiểm tra độ làm chủ)
1. **Tại sao bảng `phieu_che_bien` vẫn lưu `so_ban` và `tram_che_bien`, còn `chi_tiet_order` lưu `don_gia_tai_thoi_diem_goi`? Vậy có vi phạm chuẩn 3NF không?**
   - *Hướng trả lời:* Theo Slide 13 Bài 6b (**Phi chuẩn hóa có chủ đích**), `don_gia` là snapshot lịch sử bất biến tại thời điểm gọi (**QT3**) nên cố ý không cập nhật khi `mon_an.don_gia` đổi; còn `so_ban` và `tram_che_bien` trên `phieu_che_bien` tránh phải JOIN 3 bảng khi KDS poll mỗi 8 giây và giữ nguyên lịch sử trạm đã làm. Không gây dị thường cập nhật giá/menu.
2. **Tại sao Quầy bia được bấm nhảy thẳng `CHO_CHE_BIEN → DA_RA_MON` mà Bếp nóng lại bị chặn `409`?**
   - *Hướng trả lời:* Quầy bia rót cốc/bình dưới 2 phút nên thao tác 2 bước sẽ nghẽn giờ cao điểm 18h; ngược lại Bếp nóng cần xác nhận `DANG_LAM` để khóa quyền Phục vụ tự hủy món (buộc phải có Quản lý duyệt hủy khi bếp đã bắt tay nấu).
3. **Khi Bếp bấm `HET_MON` cho 1 phiếu, điều gì xảy ra với các bàn khác đã gọi món đó từ 2 phút trước?**
   - *Hướng trả lời:* Hệ thống khóa `mon_an.con_mon = FALSE` để chặn toàn bộ lượt gọi mới (QT2), nhưng **không** tự hủy các phiếu `CHO_CHE_BIEN` đã gọi trước đó; màn hình `/kds` hiển thị cờ cảnh báo đỏ (`mon_da_het = true`) để Bếp chủ động kiểm tra nguyên liệu làm nốt hay báo hết từng phiếu.
4. **Nếu mạng lag làm M2 gửi trùng `dispatch_order_items` 2 lần cho cùng 1 món, hệ thống có rót 2 lần và trừ tồn 2 lần không?**
   - *Hướng trả lời:* Không. Khóa `ma_chi_tiet UNIQUE` trên `phieu_che_bien` kết hợp kiểm tra `get_ticket_by_order_item(ma_chi_tiet)` ngay đầu vòng lặp `dispatch_order_items` giúp hàm đạt tính **idempotent** — trả về phiếu cũ và không trừ `so_luong_con_lai` lần thứ 2.
5. **Tại sao `so_luong_con_lai` để `NULL` mặc định thay vì bắt nhập tồn kho cho 100% món ăn?**
   - *Hướng trả lời:* Phù hợp thực tế quán bia hơi Việt Nam: món chế biến chung nguyên liệu (*bò xào, lẩu*) không thể cân đong từng đĩa vào giờ cao điểm nên dùng nút gạt `con_mon` (`NULL`); chỉ các món bán theo con/suất đếm được (*vịt nướng nguyên con, cá chép*) mới nhập số tồn đầu ca để tự động trừ và tự khóa khi chạm `0`.
