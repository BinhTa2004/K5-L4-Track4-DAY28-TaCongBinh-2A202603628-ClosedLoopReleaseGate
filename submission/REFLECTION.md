# Phản tư và khai báo sử dụng AI · Lab Day 28 (Buổi 13)

## 1. Khai báo sử dụng công cụ AI

- **Công cụ** Codex (OpenAI).
- **Phạm vi hỗ trợ** Đọc yêu cầu, triển khai các TODO và hai bài stretch, chạy kiểm thử, tổng hợp số đo và soạn báo cáo. Năm dự đoán được ghi trước lần chạy dữ liệu MSHV, sau khi đã xem tài liệu và kết quả trên hai bộ mẫu.

## 2. Kiểm chứng độc lập

Trong lần chạy có hỗ trợ Codex, phép đối chiếu B1 đếm trực tiếp từng giá trị `latencies_v2_ms` trong log cá nhân. Có 47/300 khung vượt 33,3 ms, tức 15,67%, khớp với `cp1_replay.json`. Phép kiểm tra này dùng dữ liệu gốc và phép đếm riêng.

Kiểm tra biên R2 bằng cách lấy bằng chứng của `v2_staged_patch` rồi chỉ thay tỷ lệ rớt khung. Ở 2,0000%, ứng viên vẫn `PROMOTE`. Ở 2,0001%, ứng viên chuyển thành `HOLD`. Kết quả xác nhận cổng chấp nhận đúng ngưỡng 2%. Bộ kiểm thử công khai đạt 26/26.

Một giả thuyết ban đầu là DAgger làm ADE vòng hở tăng. Kết quả thực đo giảm từ 0,957988 m xuống 0,658783 m, vì vậy phần đối chiếu trong báo cáo ghi dự đoán này là sai.
