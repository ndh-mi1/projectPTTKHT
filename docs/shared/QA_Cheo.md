# Kịch bản Playtest / QA Chéo (`QA_Cheo.md`)

Quy định: Mỗi thành viên test thủ công phân hệ của đồng đội trên nhánh `main` sau khi ghép nối và ghi rõ kết quả thực tế.

| ID | Phân hệ / Người kiểm tra | Bước thao tác | Kết quả kỳ vọng | Kết quả thực tế | Ghi chú / Mã lỗi |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `PT-01` | M1 → M2 (Mở bàn từ bàn trống / đặt bàn) | `1. Chọn bàn TRONG -> Mở bàn -> Ghi nhận số khách` | Bàn chuyển `DANG_PHUC_VU`, tạo `don_phuc_vu` | CHỜ GHÉP (16/12) | |
| `PT-02` | M2 → M3 (Gọi món nhiều đợt & tách 2 trạm) | `1. Gọi 2 bia hơi + 1 bò xào (ghi chú ít cay) ở Đợt 1 -> Gửi bếp` | Bia vào tab Quầy bia (`QUAY_BIA`), Bò xào vào Bếp nóng (`BEP_NONG`) | CHỜ GHÉP (16/12) | |
| `PT-03` | M3 (Quầy bia 1 chạm & Báo hết món QT2) | `1. Quầy bia bấm Ra món -> Bếp bấm Hết món 1 món -> M2 thử gọi lại món đó` | Quầy bia ra món 1 chạm; món bị khóa `con_mon=FALSE`; M2 bị chặn gọi thêm | CHỜ GHÉP (16/12) | |
| `PT-04` | M2 → M4 (Chuyển/Gộp bàn → Tạm tính → Thanh toán QR/Tiền mặt → Chốt ca) | `1. Chuyển/gộp bàn -> Thu ngân thanh toán -> Trả bàn TRONG -> Chốt ca` | Hóa đơn khớp tổng đợt, bàn trả `TRONG`, báo cáo ca khớp doanh thu | CHỜ GHÉP (16/12) | |
