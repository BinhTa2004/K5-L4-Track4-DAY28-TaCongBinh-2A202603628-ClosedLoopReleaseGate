# Gợi ý gỡ lỗi (khái niệm & ca biên) · Lab Day 28 (`t4d28`)

Chạy `python run.py hint CP<n>` để xem gợi ý theo mốc. Tài liệu này tập trung vào tư duy kiểm định và các ca biên dễ mắc lỗi, không chép sẵn mã cài đặt.

## CP1 · Phát lại nhật ký (`starter/replay.py`)

- **Lỗi `B1` (`realtime_drop_rate`):** Tại sao một mô hình có độ trễ trung bình 27 ms (nhỏ hơn 33,3 ms ở 30 Hz) vẫn có thể rớt 15 % số khung ở cảnh đông người? Hãy kiểm tra hàm có đang gộp trung bình trước khi so sánh ngưỡng hay không.
- **`validate_manifest`:** Phân biệt giữa khoá tồn tại nhưng chứa giá trị `None` hoặc chuỗi chỉ toàn khoảng trắng với giá trị hợp lệ.

## CP2 · Vòng hở so với Vòng kín (`starter/open_vs_closed.py`)

- **Lỗi `B2` (`closed_loop_score`):** Trong chấm điểm an toàn vòng kín (CARLA/nuPlan, Slide 36), va chạm là phép **nhân hệ số 0** hay phép trừ điểm tuyến tính?
- **`rank_reversal_summary`:** Chú ý chiều tốt ngược nhau giữa L2 vòng hở (nhỏ hơn là tốt hơn) và điểm lái vòng kín (lớn hơn là tốt hơn) trước khi tính tương quan hạng Spearman.

## CP3 · Kịch bản, biên an toàn và tác nhân phản ứng (`starter/scenarios.py`)

- **`min_ttc`:** Kiểm tra đủ 3 ca biên: mảng rỗng, đã va chạm (`gap <= 0`), và không có thời điểm nào tiến lại gần (`v_close <= 0`).
- **`scenario_grid_coverage`:** Độ bao phủ miền vận hành đo tỷ lệ **số ô tham số có ít nhất một sự kiện**, không cộng tổng số đoạn log.
- **`find_failure_boundary`:** Biên an toàn tối thiểu `gap_crit` tại một mức trễ là khoảng hở nhỏ nhất sao cho **toàn bộ các khoảng hở lớn hơn hoặc bằng nó** đều không va chạm (tránh chọn nhầm một ô xanh đơn lẻ nằm trước một ô đỏ).

## CP4 · Wilson CI, Scene-Cluster Bootstrap và Oracle Substitution (`starter/diagnosis.py`)

- **Lỗi `B3` (`rule_of_three_upper_bound`):** Không thấy va chạm trong 30 lượt chạy KHÔNG có nghĩa xác suất lỗi bằng 0. Xem lại cận trên 95 % theo phân phối nhị thức (Slide 48).
- **`scene_cluster_bootstrap_ci`:** Đơn vị lấy mẫu lại có hoàn lại là **cả cụm cảnh (`cluster_id`)**, không phải từng lượt chạy riêng lẻ — nhờ đó phản ánh đúng sự tăng phương sai khi các lượt trong cùng một cảnh tương quan nhau.
- **`oracle_bottleneck_attribution`:** Khi hai khối có mức tăng bằng nhau trong sai số số thực `1e-12`, dùng thứ tự chữ cái tên khối để phá hoà tất định.

## CP5 · Cổng phát hành, độ trễ 200 ms và tinh chỉnh lá chắn an toàn (`starter/release_gate.py`)

- **Lỗi `B4` (`stress_degradation_drop`):** Khi độ trễ tăng từ 0 ms lên 200 ms làm tỷ lệ thành công giảm từ 0,90 xuống 0,58, mức suy giảm phải mang dấu dương (`+0,32`).
- **`evaluate_release_gate` & `choose_release_plan`:** Xét điều kiện chặn khẩn cấp `ROLLBACK` trước `PROMOTE`/`HOLD`. Nếu không có ứng viên nào đạt `PROMOTE`, bắt buộc giữ nguyên bản đang chạy (`keep_v1`, `HOLD_ALL`) — tuyệt đối không hard-code tên ứng viên.
- **`tune_safety_shield`:** Lá chắn TTC quá nhỏ sẽ để lọt va chạm; lá chắn TTC quá lớn sẽ khiến robot phanh gắt liên tục làm tụt điểm tiến độ. Hãy tối ưu theo thứ tự từ điển: giảm tối đa tỷ lệ va chạm trước, sau đó tối đa hoá điểm lái trung bình trên tập tuning.
