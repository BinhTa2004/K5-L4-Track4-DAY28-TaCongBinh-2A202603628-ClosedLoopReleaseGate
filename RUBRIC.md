# Rubric (100 điểm) · Lab Day 28 (`t4d28`)

Điểm cuối = `min(100, core + bonus)`, thấp nhất là 0. Phần `core` gồm 70 điểm máy chấm (D) và 30 điểm giảng viên chấm (J); phần `bonus` (stretch) tối đa +10 điểm.

## D · Điểm máy chấm (70 điểm)

Máy chấm chạy lại các hàm trong `starter/` trên bộ kiểm thử ẩn và 5 gói dữ liệu ẩn `H1–H5` (trong đó nút thắt cổ chai số 1 và gói ứng viên qua cổng thay đổi theo từng bộ ẩn, nên mọi kiểu hard-code tên khối hoặc tên ứng viên đều mất điểm). Riêng thử thách mở `safe_policy_action` (15 điểm) chấm trên gói Release Pack `E1–E5` do giảng viên phát cuối buổi. Bạn chạy `python evaluate.py` để tự kiểm tra trên hai bộ công khai `P1, P2`.

| Dòng | Tiêu chí | Điểm | Cách chấm |
|---|---|---|---|
| **R1** | CP1 (`replay.py`): `validate_manifest` (2), `compare_replay_outputs` (2), `perception_slice_diff` (3) | **7** | chạy lại hàm trên ca kiểm thử ẩn |
| **R2** | CP2 (`open_vs_closed.py`): `open_loop_ade` (2), `rank_reversal_summary` (3), đảo ngược thứ hạng trên `H1–H5` (3) | **8** | chạy lại hàm trên test và `H1–H5` |
| **R3** | CP3 (`scenarios.py`): `min_ttc` (2), `scenario_grid_coverage` (3), `compare_agent_modes` (2), `find_failure_boundary` (4) | **11** | chạy lại hàm trên ca kiểm thử ẩn |
| **R4** | CP4 (`diagnosis.py`): `wilson_interval` (2), `paired_rollout_diff` (2), `scene_cluster_bootstrap_ci` (3), `oracle_bottleneck_attribution` trên `H1–H5` (4) | **11** | chạy lại hàm trên test và `H1–H5` |
| **R5** | CP5 (`release_gate.py`): `evaluate_release_gate` (4), `choose_release_plan` (3), `tune_safety_shield` (3), **Thử thách mở `safe_policy_action` chấm phân bậc liên tục trên gói Release Pack cuối buổi `E1–E5` (15)** | **25** | chạy `evaluate.py --pack t4d28-final-eval-pack.zip` |
| **R6** | Đã phát hiện và sửa đúng 4 lỗi cài sẵn `B1`–`B4`, mỗi lỗi 2 điểm | **8** | chạy lại hàm trực tiếp |

## J · Điểm giảng viên chấm (30 điểm)

| Dòng | Tiêu chí | Điểm | Đạt (Adequate ~60 %) | Tốt (Strong 100 %) |
|---|---|---|---|---|
| **J1** | Dự đoán và đối chiếu | **5** | Điền đủ 5 dự đoán, có đối chiếu kết quả | Giải thích rõ cơ chế vật lý/thống kê đằng sau những câu dự đoán lệch trực giác |
| **J2** | Bẫy vòng hở vs vòng kín & Tác nhân phản ứng | **8** | Nêu đúng bảng xếp hạng và số va chạm đuôi giả | Giải thích sâu cơ chế shortcut của `EgoMLP`, giới hạn lực phanh do học bắt chước (Behavior Cloning, BC) của `PercMLP`, và vì sao replay cứng loại nhầm cả planner an toàn |
| **J3** | Thống kê Wilson, `3/N` & Độ bao phủ kịch bản | **7** | Báo đúng khoảng Wilson, `p_max(30)` và tỷ lệ bao phủ ô | Giải thích vì sao 90 đoạn log chỉ phủ chưa tới nửa miền vận hành và ý nghĩa của 10+ cặp bất đồng (`discordant_pairs`) |
| **J4** | Chẩn đoán Oracle & Phiếu phát hành cuối | **7** | Xác định đúng nút thắt #1 và quyết định của từng ứng viên | Đề xuất lộ trình khắc phục cụ thể (thu dữ liệu lát cắt nào, chạy thử song song ở chế độ bóng (*shadow mode*: dự đoán ngầm, chưa điều khiển robot thật) ra sao; mô tả đúng đường cong trễ thực đo, kể cả khi nó phẳng, và nêu khi nào độ trễ truyền lệnh mới đáng lo) |
| **J5** | Phản tư & khai báo sử dụng AI | **3** | Khai báo trung thực trong `REFLECTION.md` | Mô tả một phép kiểm chứng độc lập bằng số hoặc test |

## Bonus · Phần mở rộng (tối đa +10 điểm)

Xem [docs/STRETCH.md](docs/STRETCH.md):
- **ST1 (+5):** Khoảng tin cậy **Bootstrap theo cảnh (`scene-level bootstrap`)** so với tính theo khung để tránh đánh giá quá tự tin khi các lượt chạy có tương quan.
- **ST2 (+5):** Săn kịch bản thất bại hiếm bằng **Cross-Entropy Method (CEM)** trên không gian `(v_init, gap_cut, extra_delay)` để tìm biên va chạm của `PercMLP_plus` nhanh gấp 5 lần quét lưới đều.

## Các trường hợp bị 0 điểm / không công nhận bài nộp

- Sửa tệp trong `FROZEN.sha256` hoặc chỉnh tay các tệp trong `results/`.
- Hard-code tên nút thắt cổ chai hoặc tên ứng viên phát hành.
- Nộp dữ liệu / `results/` sinh từ `MSHV.txt` của người khác.
