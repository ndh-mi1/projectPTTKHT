# Chương 1 (Phần 1.4) & Chương 2 (Phần 2.1): Quy trình Phát triển và Yêu cầu Phi chức năng Hệ thống

**Dự án:** Hệ thống Quản lý Phục vụ Bàn tại Nhà hàng Bia hơi (Nhóm 11 — MI3120)  
**Phụ trách biên soạn:** Nguyễn Đình Huy (MSSV: 202418918) — Thành viên Role A

---

## 1.4. Lựa chọn quy trình phát triển phần mềm

Nhóm lựa chọn mô hình **RUP (Rational Unified Process)** kết hợp **phát triển lặp ngắn (Iterative, chu kỳ lặp 2 tuần/giai đoạn)** cho dự án Hệ thống Quản lý Phục vụ Bàn tại Nhà hàng Bia hơi.

### 1.4.1. Đặc điểm bài toán và lý do lựa chọn

Bài toán phục vụ bàn tại nhà hàng bia hơi có đặc thù:
1. Nghiệp vụ cốt lõi gắn chặt giữa nhiều vị trí làm việc theo thời gian thực (Thu ngân/Phục vụ mở bàn và gọi món, Bếp/Quầy bia xử lý phiếu ra món, Thu ngân kết ca và đối soát thanh toán QR/tiền mặt).
2. Nhóm gồm 4 thành viên thực hiện song song 4 phân hệ (M1–M4) trên cùng một hệ thống, đòi hỏi phải chốt sớm kiến trúc phân tầng, mô hình dữ liệu và các hợp đồng giao diện trước khi triển khai chi tiết.
3. Trong đồ án môn học, yêu cầu vừa phải hoàn thiện đầy đủ hồ sơ Phân tích và Thiết kế (Use Case, ER, OOAD, CSDL 3NF), vừa phải chạy thử nghiệm được trên môi trường thực tế (Next.js + FastAPI + Supabase).

Do đó, RUP là lựa chọn phù hợp nhất vì:
- **Hướng kiến trúc (Architecture-centric):** Đóng băng bộ hợp đồng `contracts/` và `000_shared_enums.sql` ngay từ pha Tinh chỉnh để 4 thành viên không bị xung đột mã nguồn hay dữ liệu.
- **Dẫn dắt theo Use Case (Use-Case driven):** Mỗi phân hệ gắn với tập Use Case cụ thể (`UC01–UC12`), truy vết xuyên suốt từ đặc tả đến biểu đồ tuần tự, lớp thiết kế và bộ kiểm thử.
- **Phát triển lặp và tăng trưởng (Iterative & Incremental):** Cho phép kiểm chứng từng vòng lặp nhỏ (xác thực/bàn -> gọi món -> KDS -> thanh toán), phát hiện sớm sai lệch giữa bản thiết kế và thực tế vận hành.

### 1.4.2. Ánh xạ 4 pha RUP vào kế hoạch thực hiện của Nhóm 11

| Pha RUP | Mục tiêu chính | Sản phẩm bàn giao (Artifacts) |
| :--- | :--- | :--- |
| **1. Khởi đầu (Inception)** | Khảo sát hiện trạng quy trình phục vụ nhà hàng bia hơi (tham khảo iPOS.vn, MISA CukCuk, Sapo FnB, KiotViet), xác định phạm vi và cây phân cấp chức năng 3 cấp. | Tài liệu khảo sát, Cây phân cấp chức năng (BFD), Danh sách 12 Use Case tổng quát và bảng phân công 4 module. |
| **2. Tinh chỉnh (Elaboration)** | Thiết kế kiến trúc phân tầng, chốt sơ đồ gói không phụ thuộc vòng, thiết kế CSDL tổng thể và đóng băng bộ hợp đồng giao tiếp giữa M1–M4. | Bộ `000_shared_enums.sql`, `001–004` migrations, 4 interface trong `backend/app/contracts/`, khung `AppShell` Frontend và hồ sơ đặc tả PTTK. |
| **3. Xây dựng (Construction)** | Các thành viên triển khai song song Backend API, Logic nghiệp vụ, giao diện từng phân hệ và viết test cho từng module. | Mã nguồn M1–M4 hoàn chỉnh, bộ kiểm thử tự động `pytest`, kiểm thử build/lint Frontend và kết nối Supabase Cloud. |
| **4. Chuyển giao (Transition)** | Ghép nối liên module, kiểm thử chéo đầu cuối theo kịch bản (đặt bàn -> gọi món -> KDS -> thanh toán QR), hoàn thiện báo cáo Word tổng hợp. | Hệ thống chạy thông suốt trên dữ liệu thực, ma trận kiểm thử, nhật ký sửa lỗi và bộ báo cáo hoàn chỉnh. |

---

## 2.1. Tổng hợp Yêu cầu Phi chức năng (Mô hình FURPS+)

Theo chuẩn mô hình **FURPS+** trong bài giảng MI3120 (Bài 7), các yêu cầu phi chức năng của hệ thống được cụ thể hóa với chỉ tiêu đo lường rõ ràng như sau:

| Nhóm tiêu chí | Yêu cầu cụ thể | Chỉ tiêu kiểm chứng thực tế |
| :--- | :--- | :--- |
| **F — Functionality (An toàn & Phân quyền)** | Mọi API nghiệp vụ (trừ `/auth/login` và `/health`) phải xác thực bằng Bearer JWT và kiểm tra vai trò RBAC (`PHUC_VU`, `BEP_QUAY_BIA`, `THU_NGAN`, `QUAN_LY`). | Yêu cầu không token trả về HTTP `401`; sai vai trò trả về HTTP `403`; khóa tạm tài khoản 5 phút sau 5 lần sai mật khẩu (HTTP `423`). |
| **U — Usability (Khả dụng giờ cao điểm)** | Giao diện thiết kế tương phản cao, chữ rõ ràng, kích thước nút đủ lớn cho thao tác nhanh bằng tay hoặc máy tính bảng tại quán bia hơi. | Không tràn ngang ở cả desktop (`1440px`) và di động (`390px`); thao tác chuyển trạng thái bàn hoặc check-in thực hiện tối đa 1–2 lần chạm. |
| **R — Reliability (Tin cậy & Toàn vẹn)** | Dữ liệu phải nhất quán giữa các thiết bị; không cho phép đặt trùng khung giờ, vượt sức chứa bàn, hoặc xóa bàn đang có khách phục vụ. | Trùng lịch đặt bàn trong khoảng `±2 giờ` hoặc xóa bàn đang `DANG_PHUC_VU` bị từ chối với HTTP `409`; phiếu quá 15 phút được chuyển `QUA_GIO` và giải phóng bàn. |
| **P — Performance (Hiệu năng & Đồng bộ)** | Cập nhật trạng thái bàn và đẩy đơn gọi món xuống bếp/quầy bia phải phản hồi tức thì, không yêu cầu nhân viên tải lại trang thủ công. | API chuẩn phản hồi dưới `300 ms` trong điều kiện mạng nội bộ/Supabase khu vực Singapore; thay đổi bảng `ban`/`dat_ban` đồng bộ qua Realtime WebSocket. |
| **S — Supportability (Bảo trì & Mở rộng)** | Tổ chức mã nguồn theo kiến trúc module độc lập (`m1..m4`), có tài liệu API tự động (OpenAPI/Swagger) và dễ chạy lại kiểm thử. | Mỗi phân hệ chỉ giao tiếp qua `app/contracts/`; bộ kiểm thử `pytest` chạy độc lập hoàn toàn với chế độ `LocalSQLite` dự phòng. |
| **+ Design Constraints (Ràng buộc thiết kế)** | Bắt buộc tách biệt rõ Lớp Biên (Boundary), Lớp Điều khiển (Control), Lớp Thực thể (Entity) và Lớp Proxy dịch vụ ngoài. | Tuân thủ đúng cấu trúc thư mục: `router.py` (Boundary) -> `service.py` (Control) -> `repository.py` (Entity) -> `proxies/` (External Proxy). |
| **+ Implementation & Interface Constraints** | Sử dụng Next.js 16 (App Router + TypeScript), FastAPI (Python), PostgreSQL 15 trên Supabase; giao tiếp HTTP JSON qua `/api/v1/*`. | Giao diện sử dụng chung `AppShell` và `apiClient.ts`; Backend xuất OpenAPI schema thống nhất tại `/docs`. |
| **+ Physical Constraints** | Có thể chạy trên máy tính thu ngân, laptop quản lý, máy tính bảng quầy bia/bếp và điện thoại nhân viên phục vụ thông qua trình duyệt web hiện đại. | Không yêu cầu cài đặt phần mềm bản quyền; hoạt động ổn định trên Chrome/Edge trên Windows và trình duyệt di động. |
