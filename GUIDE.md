# Gợi ý gỡ lỗi (khái niệm & ca biên) · Lab Day 28 (`t4d28`)

Chạy `python run.py hint CP<n>` để xem gợi ý theo mốc. Tài liệu này tập trung vào tư duy kiểm định và các ca biên dễ mắc lỗi, không chép sẵn mã cài đặt.

## CP0 · Cài đặt và dự đoán (không có gợi ý kỹ thuật)

CP0 là bước cài đặt môi trường, ghi `MSHV.txt`, chạy `gen-data` / `init-report` và điền 5 dự đoán vào `submission/REPORT.md`; không có hàm nào cần sửa nên không có gợi ý gỡ lỗi. Lỗi thường gặp: quên kích hoạt `.venv` (hoặc gọi `.venv/bin/python run.py ...`) nên thiếu `numpy`; xem [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). Hãy điền đủ dự đoán TRƯỚC khi chạy `python run.py all`.

## CP1 · Phát lại nhật ký (`starter/replay.py`)

- **Lỗi `B1` (`realtime_drop_rate`):** Tại sao một mô hình có độ trễ trung bình 27 ms (nhỏ hơn 33,3 ms ở 30 Hz) vẫn có thể rớt 15 % số khung ở cảnh đông người? Hãy kiểm tra hàm có đang gộp trung bình trước khi so sánh ngưỡng hay không.
- **`validate_manifest`:** Phân biệt giữa khoá tồn tại nhưng chứa giá trị `None` hoặc chuỗi chỉ toàn khoảng trắng với giá trị hợp lệ.

## CP2 · Vòng hở so với Vòng kín (`starter/open_vs_closed.py`)

- **Lỗi `B2` (`closed_loop_score`):** Trong chấm điểm an toàn vòng kín (như CARLA, nuPlan; xem lại phần chấm điểm an toàn vòng kín trong bài giảng), va chạm là phép **nhân hệ số 0** hay phép trừ điểm tuyến tính?
- **`rank_reversal_summary`:** Chú ý chiều tốt ngược nhau giữa L2 vòng hở (nhỏ hơn là tốt hơn) và điểm lái vòng kín (lớn hơn là tốt hơn) trước khi tính tương quan hạng Spearman.

## CP3 · Kịch bản, biên an toàn và tác nhân phản ứng (`starter/scenarios.py`)

- **`min_ttc`:** Kiểm tra đủ 3 ca biên: mảng rỗng, đã va chạm (`gap <= 0`), và không có thời điểm nào tiến lại gần (`v_close <= 0`).
- **`scenario_grid_coverage`:** Độ bao phủ miền vận hành đo tỷ lệ **số ô tham số có ít nhất một sự kiện**, không cộng tổng số đoạn log.
- **`find_failure_boundary`:** Biên an toàn tối thiểu `gap_crit` tại một mức trễ là khoảng hở nhỏ nhất sao cho **toàn bộ các khoảng hở lớn hơn hoặc bằng nó** đều không va chạm (tránh chọn nhầm một điểm không va chạm đơn lẻ nhưng phía sau vẫn còn điểm bị va chạm).

## CP4 · Wilson CI, Scene-Cluster Bootstrap và Oracle Substitution (`starter/diagnosis.py`)

- **Lỗi `B3` (`rule_of_three_upper_bound`):** Không thấy va chạm trong 30 lượt chạy KHÔNG có nghĩa xác suất lỗi bằng 0. Xem lại cận trên 95 % theo phân phối nhị thức (xem lại phần quy tắc 3/N trong bài giảng).
- **`scene_cluster_bootstrap_ci`:** Đơn vị lấy mẫu lại có hoàn lại là **cả cụm cảnh (`cluster_id`)**, không phải từng lượt chạy riêng lẻ — nhờ đó phản ánh đúng sự tăng phương sai khi các lượt trong cùng một cảnh tương quan nhau.
- **`oracle_bottleneck_attribution`:** Khi hai khối có mức tăng bằng nhau trong sai số số thực `1e-12`, hãy chọn khối có tên đứng trước theo thứ tự bảng chữ cái để kết quả luôn cố định.

## CP5 · Cổng phát hành, độ trễ 200 ms và tinh chỉnh lá chắn an toàn (`starter/release_gate.py`)

> Lưu ý: ở hành lang mô phỏng này, trễ thêm `200 ms` nằm trong biên an toàn của các planner nên đường cong `latency_stress_curve` thường phẳng; quy tắc `R6` là cổng an toàn dự phòng và có thể đạt tầm thường. Hãy báo cáo đúng đường cong bạn đo được, đừng suy diễn thêm.

- **Lỗi `B4` (`stress_degradation_drop`):** Khi độ trễ tăng từ 0 ms lên 200 ms làm tỷ lệ thành công giảm từ 0,90 xuống 0,58, mức suy giảm phải mang dấu dương (`+0,32`). Số `0,90 → 0,58` chỉ là số minh hoạ cho test đơn vị; đầu ra thật của lab trên dữ liệu MSHV của bạn có thể cho mức giảm bằng `0`.
- **`evaluate_release_gate` & `choose_release_plan`:** Xét điều kiện chặn khẩn cấp `ROLLBACK` trước `PROMOTE`/`HOLD`. Nếu không có ứng viên nào đạt `PROMOTE`, bắt buộc giữ nguyên bản đang chạy (`keep_v1`, `HOLD_ALL`) — tuyệt đối không hard-code tên ứng viên.
- **`tune_safety_shield`:** Lá chắn TTC quá nhỏ sẽ để lọt va chạm; lá chắn TTC quá lớn sẽ khiến robot phanh gắt liên tục làm tụt điểm tiến độ. Ưu tiên giảm tỷ lệ va chạm xuống thấp nhất trước; nếu nhiều bộ tham số có cùng tỷ lệ va chạm thì mới chọn bộ có điểm lái trung bình cao hơn, trên tập tuning.

## Thử thách mở · `safe_policy_action` (cuối `starter/release_gate.py`)

Chỉ làm sau khi CP1–CP5 đã đạt. Hàm này không có công thức cho sẵn: bạn tự thiết kế bộ điều khiển từ các trường `obs` ghi trong docstring. Giảng viên chấm trên gói Release Pack `E1–E5` phát cuối buổi, gồm các tình huống khắc nghiệt hơn dữ liệu mẫu (mặt đường ướt, trễ và nhiễu cao, rớt khung cảm biến, người đi bộ dừng đột ngột, hành lang dài). Vì vậy hãy tránh gắn cứng tham số theo riêng dữ liệu `MSHV` của bạn, và đừng chỉ đi thật chậm để né va chạm vì tiến độ lộ trình cũng được tính điểm. Dùng `python evaluate.py` để xem điểm xem trước trên P1, P2.
