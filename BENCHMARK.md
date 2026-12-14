# Định nghĩa chỉ số và ngưỡng đánh giá · Lab Day 28 (`t4d28`)

## 1. Các chỉ số trên Phiếu phát hành

| Chỉ số | Định nghĩa | Ngưỡng cổng phát hành (`candidates.json`) |
|---|---|---|
| `frame_drop_rate` | Tỷ lệ khung có thời gian xử lý `> 33,3 ms` (chu kỳ camera 30 Hz) | `≤ 2,0 %` (`0.02`) |
| `min_slice_delta` | Mức thay đổi Recall tệ nhất qua 4 lát cắt (`v2 - v1`) | `≥ −2,0 điểm %` (Rollback nếu `< −12,0 điểm %`) |
| `closed_loop_score` | `0` nếu va chạm; ngược lại `progress × 0.7^stop × 0.8^near × 0.9^hard`, trong đó `progress` là tỷ lệ hoàn thành lộ trình; `stop`, `near`, `hard` lần lượt là số lần dừng gấp hoặc vi phạm dừng, số lần suýt va chạm và số lần phanh gắt | Dùng để xếp hạng vòng kín |
| `closed_loop_wilson_low` | Cận dưới khoảng tin cậy Wilson 95 % của tỷ lệ thành công vòng kín (60 kịch bản) | `≥ 80,0 %` (`0.80`) |
| `reactive_grid_crash_rate` | Tỷ lệ ô va chạm trên lưới 30 kịch bản cắt ngang với tác nhân phản ứng | `≤ 12,0 %` (Rollback nếu `> 40,0 %`) |
| `stress_200ms_success` | Tỷ lệ thành công vòng kín khi cộng thêm `200 ms` độ trễ toàn chuỗi (quy tắc `R6_latency_robustness`) | `≥ 72,0 %` (`0.72`) |

> **Lưu ý trung thực về `stress_200ms_success`.** Ở hành lang mô phỏng này, mức trễ thêm `200 ms` nằm trong biên an toàn của các planner nên đường cong thành công theo độ trễ (`latency_stress_curve` trong `results/cp5_release_gate.json`) thường **phẳng** trong dải `0–200 ms`: giá trị tại `200 ms` trùng giá trị tại `0 ms`, và mức giảm `v2_unpatched_drop_0_to_200ms` thường bằng `0`. Vì vậy `R6` là một *cổng an toàn dự phòng* và có thể đạt một cách tầm thường; ứng viên đạt `R6` **không** có nghĩa hệ thống chịu được độ trễ lớn hơn. Khi một ứng viên trượt `R6`, nguyên nhân thường là độ trễ nhận diện (`det_detect_delay`) hoặc việc bỏ sót vật cản chứ không phải `200 ms` trễ truyền lệnh. Chỉ khi trễ thêm lớn hơn nhiều (cỡ `0,3–0,4 s` trở lên) đường cong mới bắt đầu tụt.

## 2. Số đo tham chiếu

Đo trên macOS arm64 (Python `3.12.15`, `numpy 2.4.6`) trên `P1, P2` và `H1–H5`:
- **CP2:** `EgoMLP` luôn đứng hạng 1 vòng hở (`ADE ≈ 0,031 m`) nhưng rớt mạnh ở vòng kín; `PercMLP_plus` và `SafeRule` dẫn đầu vòng kín (`score ≈ 0,95–1,00`), hệ số tương quan hạng Spearman âm (`−0,60` đến `−0,20`).
- **CP3:** Chuyển tác nhân phía sau từ `replay` sang `reactive` loại bỏ `55–60` vụ va chạm đuôi giả trên 60 kịch bản. Nhật ký tự nhiên (90 đoạn) chỉ bao phủ `45 %` số ô miền vận hành.
- **CP4–CP5:** `Oracle Substitution` tách bạch rõ hai nhóm dữ liệu có nút thắt #1 là `perception` hoặc `planner`. Toàn bộ `python run.py all` hoàn tất trong khoảng 2,5 giây (tuỳ máy). Đường cong trễ `0 / 100 / 200 ms` phẳng (xem lưu ý dưới bảng chỉ số); lưới CP3 (6 khoảng cách × trễ `0–300 ms`) cho `PercMLP` va chạm `6/6` ở mọi mức trễ, còn `PercMLP_plus` và `SafeRule` gần như không đổi theo trễ.
