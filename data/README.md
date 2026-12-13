# Dữ liệu Lab Day 28 (`t4d28`)

Chạy `python run.py gen-data` sau khi điền `MSHV.txt` để sinh thư mục `data/my_data/` (được `.gitignore` bỏ qua) gồm:

- `manifests.json`: thẻ kê khai lần chạy (`run_manifest`) và bảng Recall theo lát cắt của `det-v1` so với `det-v2` (nhận từ Buổi 12).
- `replay_logs.npz`: chuỗi điểm tin cậy phát lại và độ trễ xử lý từng khung hình ở 30 Hz (`33,3 ms`/khung).
- `openloop_windows.npz`: 80 cửa sổ quỹ đạo người điều khiển thật để đo sai số L2 vòng hở tại 1, 2, 3 giây.
- `scenarios.npz`: 60 kịch bản hành lang vòng kín ghép cặp và 90 sự kiện nhật ký tự nhiên để đo độ bao phủ miền vận hành.
- `candidates.json`: ngưỡng cổng phát hành 6 quy tắc chốt trước khi đo và cấu hình 3 gói ứng viên phát hành.
