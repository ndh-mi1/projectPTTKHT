# Đối chiếu Rubric & Hợp đồng Dữ liệu Nhóm 11 (MI3120)

> Nguồn chuẩn: Kế hoạch Đồ án Nhóm 11 (MI3120 — Phân tích Thiết kế Hệ thống, hạn nộp **18/12/2026**).  
> Trọng tâm: **~70% Phân tích & Thiết kế Hệ thống** (Chương 1–4) + **~30% Cài đặt mô phỏng & Kiểm thử** (Chương 5–6).

## 1. Bảng đối chiếu Rubric → Tài liệu & Thư mục Repo

| Mục tiêu / Chương (Kế hoạch MI3120) | Nội dung & Chuẩn bắt buộc | Thư mục / File trong Repo | Gói phụ trách |
| :--- | :--- | :--- | :---: |
| **Khung chung & Khảo sát** | Trang bìa, Phân công 4×25%, Khảo sát 4 phần mềm (iPOS, CukCuk, Sapo, KiotViet), Cây phân cấp 3 cấp, RUP/Lặp | `docs/shared/`, `README.md` | **Gói A** (Kiến trúc), **Gói B** (Khảo sát/UseCase), **Gói D** (Gom báo cáo) |
| **Chương 1:** Khảo sát & Yêu cầu | 5 đặc thù bia hơi, Swimlane Activity Diagram, Use Case tổng quát & phân rã, Đặc tả UC + SSD + Phi chức năng | `docs/m1..m4/`, `docs/shared/` | Từng gói làm phần mình; **Gói B** ghép Use Case tổng |
| **Chương 2:** ER 3 mức (Bài 4) | Quy ước mã hóa (5 tiêu chuẩn), biến đổi ER Mở rộng → Kinh điển (QT 1–4.1) → Hạn chế (QT 5–6) cho 14 bảng | `docs/shared/ER_3Muc_va_ChuanHoa_3NF.md`, `docs/shared/schema_14_bang.dbml` | **Gói C** (ghép toàn cục) |
| **Chương 3:** Phân tích OOAD | Kiến trúc phân tầng (Next.js + FastAPI + Supabase), 3 lớp BCE, Sequence & Communication, Analysis Class | `docs/m1..m4/`, `docs/shared/` | Từng gói; **Gói A** (kiến trúc), **Gói B** (Class tổng) |
| **Chương 4:** Thiết kế Hệ thống & CSDL | Package/Design Class, **3NF**, **Từ điển dữ liệu 8 cột (Slide 12 Bài 6b)**, Phi chuẩn có chủ đích (Slide 13), Index & Trigger (Slide 15), REST API | `supabase/migrations/000..005*.sql`, `docs/m1..m4/`, `docs/shared/` | **Gói C** (3NF toàn cục & M3), từng gói tự viết từ điển bảng mình |
| **Chương 5:** Cài đặt & Kiểm thử | Dữ liệu mẫu (`005_seed.sql`), ảnh chụp 4 phân hệ, kịch bản & số liệu test thật | `backend/`, `frontend/`, `supabase/migrations/005_seed.sql`, `docs/shared/MaTran_Test.md`, `QA_Cheo.md`, `BugLog.md` | Cả 4 gói (Gói C viết `005_seed.sql`) |
| **Chương 6 & Vấn đáp** | Kết luận, hướng phát triển, Clean-Room ≤ 3 phút, Phiếu vấn đáp (Breakpoint, Live OCP, Fault Injection) | `README.md`, `docs/m1..m4/Phieu_VanDap*` | **Gói D** (gom báo cáo PDF) + cả nhóm |

---

## 2. Hợp đồng Dữ liệu & Nghiệp vụ M2 ↔ M3 (`IMenuKdsService`)

File khóa interface: `backend/app/contracts/menu_kds.py` (không sửa chữ ký hàm).

### 2.1. `get_menu_item_snapshot(mon_id: UUID) -> dict`
Dùng khi M2 tạo/cập nhật chi tiết order:
- **Kiểm tra QT2:** Nếu `mon_an.con_mon == False` (hoặc `so_luong_con_lai == 0`), M3 từ chối trả snapshot (ném lỗi nghiệp vụ rõ ràng để M2 chặn gọi thêm).
- **Payload trả về:**
  ```json
  {
    "ma_mon": "UUID",
    "ma_mon_code": "M-BIA01",
    "ten_mon": "Bia hơi Hà Nội (cốc 330ml)",
    "don_vi_tinh": "Cốc",
    "don_gia": 12000,
    "tram_che_bien": "QUAY_BIA",
    "con_mon": true,
    "so_luong_con_lai": null
  }
  ```
  *(M2 chụp cứng `don_gia` vào `chi_tiet_order` tại thời điểm gọi theo **QT3**.)*

### 2.2. `dispatch_order_items(don_id: UUID, items: list[dict]) -> None`
Dùng khi M2 xác nhận gửi 1 đợt gọi món xuống KDS:
- **Cấu trúc bắt buộc của mỗi phần tử trong `items`:**
  | Key | Kiểu | Bắt buộc | Ghi chú |
  | :--- | :--- | :---: | :--- |
  | `ma_chi_tiet` | `UUID \| str` | Có | Khóa chống gửi trùng (idempotent `UNIQUE` trên `phieu_che_bien`) |
  | `ma_mon` | `UUID \| str` | Có | Mã món thuộc `public.mon_an` |
  | `so_ban` | `str` | Có | Số bàn hiển thị trên KDS (vd: `"SV-01"`) |
  | `dot_goi` | `int` (`>= 1`) | Có | Đợt gọi thứ mấy của đơn (`1, 2, 3...`) |
  | `so_luong` | `int` (`> 0`) | Có | Số lượng gọi |
  | `ghi_chu` | `str \| None` | Không | Ghi chú bếp (vd: `"Ít cay, không hành"`) |

- **Quy tắc xử lý tại M3 (đã chốt):**
  1. **Tách 2 trạm tự động:** M3 đọc `danh_muc_mon.tram_che_bien` của từng món để tạo phiếu vào `QUAY_BIA` hoặc `BEP_NONG`.
  2. **Chế độ Quầy bia (`QUAY_BIA`) độc lập & nhanh:** Hỗ trợ 1 chạm `CHO_CHE_BIEN -> DA_RA_MON` (hoặc qua `DANG_LAM`); **Bếp nóng (`BEP_NONG`)** đi theo `CHO_CHE_BIEN -> DANG_LAM -> DA_RA_MON`.
  3. **Hết món (`HET_MON` — QT2):** Khi Bếp/Quầy chuyển 1 phiếu sang `HET_MON`, Trigger & Service tự động khóa `mon_an.con_mon = FALSE` để chặn toàn bộ order mới. Các phiếu `CHO_CHE_BIEN` đã gọi từ trước **không tự hủy**, được giữ nguyên và gắn cảnh báo để Bếp xử lý nốt hoặc báo hết từng phiếu.
  4. **Theo dõi tồn tùy chọn (`so_luong_con_lai INT NULL`):** `NULL` = không đếm tồn (mặc định món bếp, gạt tay qua `con_mon`); nếu có số `>= 0` = trừ dần khi `dispatch_order_items`, chạm `0` tự khóa `con_mon = FALSE`.
  5. **Giá bán dương (`don_gia > 0`):** Không tồn tại món giá `0đ` trong thực đơn để loại bỏ rủi ro spam/lạm dụng.
