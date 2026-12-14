# Xử lý sự cố thường gặp · Lab Day 28 (`t4d28`)

| Triệu chứng | Nguyên nhân phổ biến | Cách khắc phục |
|---|---|---|
| `test_b1` báo sai tỷ lệ rớt khung | Có thể còn lỗi cài sẵn `B1` trong `starter/replay.py` | Đối chiếu cách hàm gộp độ trễ với đề bài ở GUIDE; đọc `python run.py hint CP1` |
| `test_b2` báo điểm va chạm khác `0.0` | Có thể còn lỗi cài sẵn `B2` trong `starter/open_vs_closed.py` | Kiểm tra điểm trả về khi `collided == True`; đọc `python run.py hint CP2` |
| Tương quan Spearman ở `CP2` bị ngược dấu | Chiều "tốt" của vòng hở (L2 nhỏ hơn là tốt) và vòng kín (điểm lớn hơn là tốt) đang ngược nhau nhưng chưa được xử lý | Quy hai bên về cùng một chiều (hạng 1 luôn là tốt nhất) trước khi tính tương quan |
| `scenario_grid_coverage` trả tỷ lệ > `1.0` | Đang đếm tổng số sự kiện thay vì số ô có ít nhất một sự kiện | Xem lại định nghĩa độ bao phủ ở GUIDE (CP3) |
| `submit-check` báo tệp kết quả đã đổi | Đã sửa mã trong `starter/` sau khi chạy `all` | Chạy lại `python run.py all` |
| `preflight` báo thiếu `data/my_data` hoặc lệch MSHV | Chưa chạy `gen-data` sau khi sửa `MSHV.txt` | Chạy `python run.py gen-data` |
| `submit-check` báo tệp frozen bị sửa | Vô tình sửa tệp trong `lib/`, `tests/`, `run.py`... | Chạy `git checkout -- <đường-dẫn-tệp>` để khôi phục bản gốc |
| `ModuleNotFoundError: No module named 'numpy'` | Chưa kích hoạt `.venv`, hoặc shell không tương tác không giữ `source .venv/bin/activate` giữa các lệnh | Gọi thẳng `.venv/bin/python run.py ...` (Windows: `.venv\Scripts\python run.py ...`) |
