# Hệ thống Quản lý Phục vụ Bàn Nhà hàng Bia hơi — Nhóm 11 (MI3120)

- **Học phần:** Phân tích Thiết kế Hệ thống (`174372-MI3120` — Khoa Toán - Tin, ĐHBK Hà Nội)
- **Thành viên Nhóm 11:** Hoàng Quốc Việt (`20237405`), Nguyễn Công Huy (`202418914`), Nguyễn Hoàng Long (`202418938`), Nguyễn Đình Huy (`202418918`)
- **Công nghệ:** Next.js (App Router, TypeScript, Tailwind CSS) + Python FastAPI + Supabase (PostgreSQL 16, Auth, Realtime)

## 1. Cấu trúc thư mục (Tách riêng 4 Module — Không sửa đè file nhau)

```text
projectPTTK/
├── materials/                  # Tài liệu bài giảng & danh sách project
├── docs/                       # Hồ sơ PTTK & Báo cáo từng module
│   ├── shared/                 # Tài liệu chung & Template báo cáo
│   ├── m1_tables_auth/         # [Gói A] Khu vực, Bàn, Đặt bàn & Auth/RBAC
│   ├── m2_orders_service/      # [Gói B] Mở bàn, Gọi món nhiều đợt, Chuyển/Gộp/Tách
│   ├── m3_menu_kds/            # [Gói C] Thực đơn & Màn hình Bếp nóng / Quầy bia
│   └── m4_billing_reports/     # [Gói D] Thu ngân, Hóa đơn, Chốt ca & Báo cáo
├── supabase/migrations/        # SQL migrations chạy theo thứ tự 000 -> 005
├── backend/                    # Python FastAPI
│   ├── app/core/               # Cấu hình chung, DB session, JWT/RBAC
│   ├── app/contracts/          # 4 Protocol giao tiếp giữa các module
│   ├── app/modules/m1..m4/     # Code riêng từng module
│   └── tests/                  # Pytest từng module
└── frontend/                   # Next.js App Router
    └── src/app/(dashboard)/    # Trang riêng từng module (tables, service, menu/kds, cashier/reports)
```

## 2. Hướng dẫn chạy nhanh cho thành viên nhóm

### Bước 1: Chạy SQL trên Supabase
Mở Supabase Dashboard → **SQL Editor**, chạy lần lượt:
1. `supabase/migrations/000_shared_enums.sql`
2. `supabase/migrations/001_m1_tables_auth.sql`
*(Các file `002..005` do Gói B, C, D bổ sung theo đúng thứ tự)*

### Bước 2: Chạy Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Điền SUPABASE_URL, SUPABASE_ANON_KEY, DATABASE_URL
uvicorn app.main:app --reload --port 8000
```
Xem tài liệu API tại: `http://localhost:8000/docs`

### Bước 3: Chạy Frontend (Next.js)
```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local   # Điền NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
npm run dev
```
Truy cập ứng dụng tại: `http://localhost:3000`
