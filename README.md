# Hệ thống Quản lý Phục vụ Bàn Nhà hàng Bia hơi — Nhóm 11 (MI3120)

Hệ thống quản lý vận hành tại bàn đặc thù cho nhà hàng bia hơi Việt Nam (gọi món nhiều đợt, tách trạm Quầy rót bia / Bếp nóng, chuyển-gộp-tách bàn, hủy món có kiểm soát, thanh toán & chốt ca), xây dựng theo chuẩn Phân tích Thiết kế Hệ thống (`174372-MI3120` — Khoa Toán - Tin, ĐHBK Hà Nội).

- **Thành viên Nhóm 11 (4 Gói × 25%):**
  - **Gói A (M1 — Bàn, Khu vực, Đặt bàn & Auth/RBAC):** Nguyễn Đình Huy (`202418918`)
  - **Gói B (M2 — Mở bàn, Gọi món nhiều đợt, Chuyển/Gộp/Tách & Khảo sát):** Nguyễn Công Huy (`202418914`)
  - **Gói C (M3 — Thực đơn, KDS Bếp/Quầy bia, ER 3 mức/3NF & Seed):** Nguyễn Hoàng Long (`202418938`)
  - **Gói D (M4 — Thu ngân, Hóa đơn, Chốt ca, Báo cáo & Gom báo cáo):** Hoàng Quốc Việt (`20237405`)
- **Công nghệ:** Next.js (App Router, TypeScript, Tailwind CSS) + Python FastAPI + Supabase (PostgreSQL 16, Auth, Realtime) + chế độ **Local Offline** (SQLite + Mock) chạy ngay không cần cấu hình Cloud.

---

## 1. Yêu cầu Môi trường
- **Python 3.11+** (đã kiểm chứng trên `Python 3.14.5`)
- **Node.js 20+** & `npm` (cho Frontend Next.js)
- **Supabase Cloud** *(tùy chọn — bỏ qua nếu chạy chế độ Local Offline dưới đây)*

---

## 2. Cài đặt & Chạy nhanh Clean-Room (≤ 3 phút)

### Cách A — Chạy Local Offline ngay (Không cần tạo `.env` hay Supabase)

1. **Clone repository:**
   ```powershell
   git clone https://github.com/ndh-mi1/projectPTTKHT.git
   cd projectPTTKHT
   ```

2. **Chạy Backend FastAPI (tự khởi tạo `bia_hoi_m1_local.db` & dữ liệu mẫu):**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
   Tài liệu Swagger UI: `http://localhost:8000/docs`

3. **Chạy Frontend Next.js (mở terminal mới ở thư mục gốc):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Truy cập ứng dụng tại: `http://localhost:3000`

4. **Tài khoản demo Local (mật khẩu chung `123456`):**
   - Quản lý: `quanly01` | Phục vụ: `phucvu01` | Bếp / Quầy bia: `bep01` | Thu ngân: `thungan01`

### Cách B — Chạy với Supabase Cloud (Tùy chọn)
1. Mở **Supabase Dashboard → SQL Editor**, chạy lần lượt 6 file trong `supabase/migrations/`:
   1. `000_shared_enums.sql`
   2. `001_m1_tables_auth.sql`
   3. `002_m2_orders_service.sql`
   4. `003_m3_menu_kds.sql`
   5. `004_m4_billing_reports.sql`
   6. `005_seed.sql` *(tự động gắn FK liên phân hệ M2 ↔ M3 và nạp dữ liệu mẫu idempotent)*
2. Sao chép `backend/.env.example` → `backend/.env` và `frontend/.env.local.example` → `frontend/.env.local` rồi điền key Supabase của nhóm.

---

## 3. Chạy Kiểm thử Tự động (Toàn Hệ thống)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
- **Kết quả đo thật hiện tại:** **`74/74 PASS`** (`5` test suites: Stage 1 `4`, M1 `3`, M2 `4`, M3 `5`, M4 `58` — `0` lỗi).
- Chi tiết kịch bản kiểm thử và QA chéo: xem `docs/shared/MaTran_Test.md`, `docs/shared/QA_Cheo.md`, `docs/shared/BugLog.md`.

---

## 4. Cấu trúc Thư mục & Hồ sơ PTTK

| Thư mục / File | Nội dung chính | Phụ trách |
| :--- | :--- | :---: |
| `supabase/migrations/000..005*.sql` | 6 script SQL theo module, trigger, index, RLS, Realtime & seed mẫu | A, B, C, D |
| `backend/app/contracts/` | 4 Protocol giao tiếp liên module (`ITableAuthService`, `IOrderService`, `IMenuKdsService`, `IBillingReportService`) | Nhóm 11 |
| `backend/app/modules/m1..m4/` | Logic nghiệp vụ & REST API tách biệt theo từng gói | A, B, C, D |
| `frontend/src/app/(dashboard)/` | Các màn hình `/tables`, `/reservations`, `/staff`, `/service`, `/menu`, `/kds`, `/cashier`, `/reports` | A, B, C, D |
| `docs/shared/` | `ER_3Muc_va_ChuanHoa_3NF.md`, `schema_14_bang.dbml`, `ER_3Muc_ToanCuc_14Bang.drawio`, `KhaoSat...`, `Rubric_Mapping.md`, `MaTran_Test.md`, `QA_Cheo.md`, `BugLog.md` | Nhóm 11 (Gói B & C chủ trì) |
| `docs/m1_tables_auth/` | Hồ sơ PTTK Role A (`.md`, `.docx`, `.drawio`, ảnh PNG & ảnh UI) | Gói A |
| `docs/m2_orders_service/` | Hồ sơ PTTK Gói B (`.md`, `.docx`, `5` file `.drawio`, `.dbml`, Phiếu Vấn đáp) | Gói B |
| `docs/m3_menu_kds/` | Hồ sơ PTTK Gói C (`HoSo_PTTK_M3_GoiC.md`, `BaoCao_Phan_GoiC_NguyenHoangLong.docx`, `.drawio`, `4` PNG, `Phieu_VanDap_GoiC_Long.md`) | Gói C |
| `docs/m4_billing_reports/` | Tài liệu Phân hệ 4 (Thu ngân & Báo cáo) | Gói D |
