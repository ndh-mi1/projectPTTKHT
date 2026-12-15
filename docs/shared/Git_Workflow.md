# Quy trình Làm việc GitHub — Nhóm 11 (MI3120)

## 1. Quy ước nhánh & Chiến lược Merge
- **Bảo vệ `main`:** Không commit/push trực tiếp lên `main`. Luôn tách nhánh từ `main` mới nhất:
  `git checkout main && git pull origin main && git checkout -b feature/<ten>-<goi>-<viec>`
  *(Ví dụ: `feature/long-c-init-db-workflow`, `feature/long-c-m3-code-tests`.)*
- **Chiến lược Merge:** Bắt buộc dùng **Merge Commit** (`Create a merge commit`, **KHÔNG Squash** và **KHÔNG Rebase**) để giảng viên chấm lịch sử commit riêng của từng thành viên.

## 2. Ranh giới Single-Writer (Không sửa đè file đồng đội)

| Gói | Phụ trách | Thư mục / File sở hữu |
| :---: | :--- | :--- |
| **Gói A** | Bàn, Khu vực, Đặt bàn, Auth/RBAC | `000_shared_enums.sql`, `001_m1_tables_auth.sql`, `m1_tables_auth/*`, `tables/`, `reservations/`, `staff/`, `docs/m1_tables_auth/*` |
| **Gói B** | Mở bàn, Gọi món nhiều đợt, Chuyển/Gộp/Tách | `002_m2_orders_service.sql`, `m2_orders_service/*`, `service/`, `docs/m2_orders_service/*` |
| **Gói C** | Thực đơn, KDS Bếp/Quầy bia, ER 3 mức/3NF, Seed | `003_m3_menu_kds.sql`, `005_seed.sql`, `m3_menu_kds/*`, `menu/`, `kds/`, `docs/m3_menu_kds/*`, `docs/shared/*` (ER/3NF/Quy trình) |
| **Gói D** | Thu ngân, Hóa đơn, Chốt ca, Báo cáo, Gom báo cáo | `004_m4_billing_reports.sql`, `m4_billing_reports/*`, `cashier/`, `reports/`, `docs/m4_billing_reports/*`, file `.docx`/`.pdf` tổng |

- **Khóa file nhị phân (`.docx`, `.pptx`):** Chỉ **1 người sửa tại 1 thời điểm** (Gói D điều phối khi gom báo cáo).
- **File hợp đồng `backend/app/contracts/*`:** Đã đóng băng. Nếu cần chỉnh chữ ký, phải thống nhất trước với cả nhóm.
- **Clean-Room `.gitignore`:** Không commit `.env`, `.env.local`, `.venv/`, `__pycache__/`, `node_modules/`, `.next/`.

## 3. Mẫu mô tả Pull Request (PR)

```markdown
## Mục tiêu
- <Tóm tắt ngắn tính năng / tài liệu trong nhánh `feature/<ten>-<goi>-<viec>`>

## Thay đổi chính
- `<path/file_1>`: <mô tả ngắn>
- `<path/file_2>`: <mô tả ngắn>

## Kiểm chứng (Verification)
- Lệnh test đã chạy: `<lệnh cụ thể>`
- Kết quả: `<X>/<X> PASS` (kèm phạm vi)
- Kiểm tra ranh giới: `git diff --name-only main` — không sửa file ngoài phạm vi phụ trách.

## Ảnh hưởng tới đồng đội (Nếu có)
- <Ghi rõ API/SQL/Hợp đồng mới hoặc nhắc đồng đội `git pull origin main`>
```
