## 1.4. Lựa chọn quy trình phát triển phần mềm

Nhóm lựa chọn quy trình **RUP (Rational Unified Process)** kết hợp **phát triển lặp ngắn (2 tuần)** để thực hiện hệ thống. Quy trình này phù hợp với đồ án 4 thành viên vì vừa tách được công việc song song theo Use Case và kiến trúc phân tầng, vừa có thể kiểm thử tích hợp theo từng vòng lặp ngắn trên môi trường thực tế.

| Pha RUP | Nội dung thực hiện | Sản phẩm đầu ra |
| :--- | :--- | :--- |
| **1. Khởi đầu** | Khảo sát nghiệp vụ nhà hàng bia hơi và 4 phần mềm hiện có (iPOS.vn, MISA CukCuk, Sapo FnB, KiotViet); chốt phạm vi hệ thống. | Bảng khảo sát, cây phân cấp chức năng 3 cấp, danh sách Use Case tổng quát. |
| **2. Tinh chỉnh** | Thiết kế kiến trúc phân tầng, mô hình ER, phân tích hướng đối tượng (BCE), chốt bảng dữ liệu và bộ hợp đồng giao diện giữa 4 phân hệ. | Lược đồ CSDL chuẩn 3NF, 4 interface trong `contracts/`, hồ sơ thiết kế chi tiết. |
| **3. Xây dựng** | Cài đặt Backend API, giao diện người dùng và kiểm thử đơn vị cho từng phân hệ độc lập. | Mã nguồn 4 phân hệ M1–M4 và bộ kiểm thử tự động từng module. |
| **4. Chuyển giao** | Tích hợp liên module trên dữ liệu mẫu, kiểm thử luồng đầu cuối và hoàn thiện báo cáo tổng hợp. | Hệ thống vận hành hoàn chỉnh và báo cáo đồ án 6 chương. |

### 1.6.4. Yêu cầu phi chức năng (FURPS+)

| Nhóm tiêu chí | Yêu cầu hệ thống |
| :--- | :--- |
| **Chức năng & Bảo mật (Functionality)** | Mọi API nghiệp vụ yêu cầu Bearer JWT hợp lệ và kiểm tra phân quyền theo 4 vai trò (`PHUC_VU`, `BEP_QUAY_BIA`, `THU_NGAN`, `QUAN_LY`); khóa tạm 5 phút nếu đăng nhập sai quá 5 lần liên tiếp (`HTTP 423`). |
| **Khả dụng (Usability)** | Giao diện trực quan, tương phản rõ, thao tác nhanh bằng ít lượt chạm trên màn hình máy tính và thiết bị di động trong giờ cao điểm. |
| **Tin cậy (Reliability)** | Đảm bảo toàn vẹn dữ liệu: không cho đặt trùng lịch trong khung `±2 giờ`, không nhận khách vượt sức chứa bàn, tự động giải phóng bàn đặt quá hạn `15 phút` và không cho xóa bàn đang phục vụ. |
| **Hiệu năng (Performance)** | Phản hồi thao tác API dưới 300 ms trong điều kiện kết nối chuẩn; trạng thái bàn và phiếu gọi món cập nhật tức thì qua cơ chế đồng bộ thời gian thực, không cần tải lại trang. |
| **Khả năng bảo trì (Supportability)** | Mã nguồn tổ chức theo kiến trúc module độc lập (`m1..m4`), giao tiếp qua hợp đồng trừu tượng, dễ mở rộng và dễ chạy kiểm thử tự động. |
| **Ràng buộc kỹ thuật (+)** | Áp dụng mô hình tách lớp Biên – Điều khiển – Thực thể – Proxy trên nền tảng Next.js 16 (Frontend), Python FastAPI (Backend) và PostgreSQL 15 / Supabase (CSDL, Auth, Realtime). |
