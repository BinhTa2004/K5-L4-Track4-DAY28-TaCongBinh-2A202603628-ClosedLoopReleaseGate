# Lộ trình Checkpoint · Lab Day 28 (`t4d28`)

| Checkpoint | Thời lượng gợi ý | Việc cần làm | Sản phẩm / Tệp | Tự kiểm tra | Commit gợi ý |
|---|---|---|---|---|---|
| **CP0** | 15 phút | Ghi `MSHV.txt`, chạy `gen-data`, `init-report`, điền 5 dự đoán vào mục 1 của `submission/REPORT.md` | `MSHV.txt`, `submission/REPORT.md` | `python run.py check CP0` → `ĐẠT` | `CP0: predictions` |
| **CP1** | 30 phút | Sửa lỗi `B1` và cài `validate_manifest`, `compare_replay_outputs`, `perception_slice_diff` | `starter/replay.py` | `python run.py check CP1` → `ĐẠT` | `CP1: log replay audit` |
| **CP2** | 35 phút | Sửa lỗi `B2` và cài `open_loop_ade`, `rank_reversal_summary` | `starter/open_vs_closed.py` | `python run.py check CP2` → `ĐẠT` | `CP2: open vs closed loop` |
| **CP3** | 35 phút | Cài `min_ttc`, `scenario_grid_coverage`, `compare_agent_modes`, `find_failure_boundary` | `starter/scenarios.py` | `python run.py check CP3` → `ĐẠT` | `CP3: scenarios and failure boundary` |
| **CP4** | 35 phút | Sửa lỗi `B3` và cài `wilson_interval`, `paired_rollout_diff`, `scene_cluster_bootstrap_ci`, `oracle_bottleneck_attribution` | `starter/diagnosis.py` | `python run.py check CP4` → `ĐẠT` | `CP4: wilson, bootstrap and oracle` |
| **CP5** | 35 phút | Sửa lỗi `B4` và cài `evaluate_release_gate`, `choose_release_plan`, `tune_safety_shield`; thử thách mở (không bắt buộc để chạy `run.py all`): `safe_policy_action` | `starter/release_gate.py` | `python run.py check CP5` → `ĐẠT` | `CP5: release gate and safety shield` |
| **CP6** | 25 phút | Chạy `python run.py all`, hoàn thiện Phiếu phát hành trong `REPORT.md` & `REFLECTION.md`, chạy `evaluate.py` và `submit-check` | `results/*`, `submission/*` | `python run.py submit-check` → `SẴN SÀNG NỘP` | `CP6: release sheet and report` |

> **Về thời lượng:** các con số trong cột "Thời lượng gợi ý" (tổng 210 phút) là thời lượng ước lượng cho người mới, đã gồm đọc tài liệu, chạy thử và điền báo cáo. Phần viết code thuần thường ngắn hơn nhiều so với con số này, đừng coi đó là mức tối thiểu phải dùng hết.

## Quy tắc khi bị chậm tiến độ

- Mỗi checkpoint có bộ test độc lập (`tests/test_cp<N>_*.py`). Nếu kẹt ở một hàm quá 15 phút, chạy `python run.py hint CP<n>` để xem gợi ý.
- Ở CP5, hãy ưu tiên hoàn thành `evaluate_release_gate` và `choose_release_plan` để `python run.py all` xuất được `results/release_sheet.json` trước khi viết nhận xét trong `submission/REPORT.md`. `safe_policy_action` là thử thách mở (15 điểm, chấm trên gói Release Pack cuối buổi do giảng viên phát), hãy làm sau khi các hàm còn lại đã đạt.
