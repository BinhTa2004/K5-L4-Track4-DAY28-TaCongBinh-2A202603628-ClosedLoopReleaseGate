# Phản tư và khai báo sử dụng AI · Lab Day 28 (Buổi 13)

## 1. Khai báo sử dụng công cụ AI

Dùng Codex (OpenAI) để đọc đề, làm các TODO và hai bài stretch, chạy test, tổng hợp số liệu và soạn báo cáo. Các dự đoán được ghi sau khi xem P1, P2 và trước khi chạy dữ liệu MSHV.

## 2. Kiểm chứng độc lập

- **B1.** Đếm trực tiếp trên log cá nhân với Codex. Có 47/300 giá trị `latencies_v2_ms` vượt 33,3 ms, tức 15,67%, khớp với `cp1_replay.json`.
- **R2.** Giữ nguyên bằng chứng của `v2_staged_patch` và chỉ đổi tỷ lệ rớt khung. Cổng trả `PROMOTE` ở 2,0000% và `HOLD` ở 2,0001%. Bộ test công khai đạt 26/26.

Dự đoán DAgger làm ADE tăng đã sai. Số đo giảm từ 0,957988 m xuống 0,658783 m.
