# Xử lý sự cố thường gặp · Lab Day 28 (`t4d28`)

| Triệu chứng | Nguyên nhân phổ biến | Cách khắc phục |
|---|---|---|
| `test_b1` báo sai tỷ lệ rớt khung | Đang so độ trễ trung bình `np.mean(lat)` thay vì đếm từng khung `lat > budget_ms` | Sửa `B1` trong `starter/replay.py` |
| `test_b2` báo điểm va chạm khác `0.0` | Bản lỗi đang trừ `0.25` thay vì trả `0.0` khi `collided == True` | Sửa `B2` trong `starter/open_vs_closed.py` |
| Tương quan Spearman ở `CP2` bị ngược dấu | Xếp hạng vòng kín theo thứ tự tăng dần giống L2 vòng hở | Đổi dấu `-closed_loop_scores` khi gán hạng để hạng 1 luôn là tốt nhất |
| `scenario_grid_coverage` trả tỷ lệ > `1.0` | Đếm tổng số sự kiện `np.sum(hist)` thay vì số ô có dữ liệu `np.sum(hist > 0)` | Đếm các ô có `hist > 0` |
| `submit-check` báo tệp kết quả đã đổi | Đã sửa mã trong `starter/` sau khi chạy `all` | Chạy lại `python run.py all` |
