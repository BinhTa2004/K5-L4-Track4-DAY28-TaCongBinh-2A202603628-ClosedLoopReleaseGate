# Hợp đồng giao diện và dữ liệu · Lab Day 28 (`t4d28`)

## 1. Tệp học viên sửa

- `MSHV.txt`
- `starter/replay.py`: `realtime_drop_rate` (sửa `B1`), `validate_manifest`, `compare_replay_outputs`, `perception_slice_diff`
- `starter/open_vs_closed.py`: `closed_loop_score` (sửa `B2`), `open_loop_ade`, `rank_reversal_summary`
- `starter/scenarios.py`: `min_ttc`, `scenario_grid_coverage`, `compare_agent_modes`, `find_failure_boundary`
- `starter/diagnosis.py`: `rule_of_three_upper_bound` (sửa `B3`), `wilson_interval`, `paired_rollout_diff`, `scene_cluster_bootstrap_ci`, `oracle_bottleneck_attribution`
- `starter/release_gate.py`: `stress_degradation_drop` (sửa `B4`), `evaluate_release_gate`, `choose_release_plan`, `tune_safety_shield`, và thử thách mở `safe_policy_action`
- `submission/REPORT.md`, `submission/REFLECTION.md`

## 2. Hợp đồng liên ngày (nhận từ Day 27 · Buổi 12)

Ở Buổi 12 (`t4d27`), học viên đã huấn luyện và lọc dữ liệu để cứu lát cắt `night_rain` của `det-v2` (`results/candidate_v2.json`). Lab Day 28 đặt chính ứng viên `det-v2` đó vào dây chuyền phát hành robot, kiểm chứng tác động phụ trên lát cắt `day_occluded`, ngân sách độ trễ 30 Hz và tương tác vòng kín với bộ lập kế hoạch.
