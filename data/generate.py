"""Bộ sinh dữ liệu kiểm thử vòng kín cá nhân hoá theo MSHV cho lab t4d28 (FROZEN).

Sinh vào `data/my_data/` gồm:
  - manifests.json       : thẻ kê khai lần chạy (hợp lệ & thiếu trường) + recall theo lát cắt của det-v1 và det-v2
  - replay_logs.npz      : điểm số phát lại (chuẩn, chạy lại khác GPU kernel, lỗi đảo thứ tự bản tin) + độ trễ từng khung
  - openloop_windows.npz : 80 cửa sổ nhật ký người điều khiển thật để chấm sai số L2 vòng hở (1, 2, 3 s)
  - scenarios.npz        : 60 kịch bản vòng kín ghép cặp (paired rollouts) + tham số sự kiện log để đo độ bao phủ ô
  - candidates.json      : ngưỡng cổng phát hành chốt trước khi đo và thông số các gói ứng viên phát hành
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np

GENERATOR_VERSION = "t4d28-v1.0"


def seed_from_mshv(mshv: str) -> int:
    digest = hashlib.sha256(f"{GENERATOR_VERSION}:{mshv.strip()}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def variant_from_seed(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    missing_choices = ["calib_id", "model_sha256", "code_commit"]
    return {
        "occluded_drop": round(float(rng.uniform(0.055, 0.095)), 3),
        "crowded_spike_ratio": round(float(rng.uniform(0.11, 0.19)), 3),
        "missing_manifest_key": str(missing_choices[int(rng.integers(0, len(missing_choices)))]),
        "primary_bottleneck": "planner" if int(seed % 2 == 0) else "perception",
        "winning_candidate": "v2_staged_patch",
    }


def generate(out_dir: Path, variant: dict, seed: int, mshv: str = "HIDDEN") -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Manifests & Perception slice recalls
    valid_manifest = {
        "run_id": f"replay-{mshv.lower()}-0417",
        "log_sha256": hashlib.sha256(f"log:{seed}".encode()).hexdigest()[:16],
        "code_commit": hashlib.sha256(f"git:{seed}".encode()).hexdigest()[:12],
        "model_sha256": hashlib.sha256(f"detv2:{seed}".encode()).hexdigest()[:16],
        "calib_id": "cal-campus-2026-11",
        "seed": int(seed % 10000),
    }
    incomplete_manifest = dict(valid_manifest)
    incomplete_manifest.pop(variant["missing_manifest_key"], None)

    v1_recalls = {
        "day_clear": round(float(rng.uniform(0.92, 0.95)), 3),
        "day_occluded": round(float(rng.uniform(0.74, 0.79)), 3),
        "night_clear": round(float(rng.uniform(0.68, 0.74)), 3),
        "night_rain": round(float(rng.uniform(0.36, 0.44)), 3),
    }
    v2_recalls = {
        "day_clear": round(v1_recalls["day_clear"] - float(rng.uniform(0.004, 0.012)), 3),
        "day_occluded": round(v1_recalls["day_occluded"] - float(variant["occluded_drop"]), 3),
        "night_clear": round(v1_recalls["night_clear"] + float(rng.uniform(0.06, 0.10)), 3),
        "night_rain": round(float(rng.uniform(0.82, 0.89)), 3),
    }
    manifests_payload = {
        "valid_manifest": valid_manifest,
        "incomplete_manifest": incomplete_manifest,
        "v1_slice_recalls": v1_recalls,
        "v2_slice_recalls": v2_recalls,
    }
    (out_dir / "manifests.json").write_text(
        json.dumps(manifests_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 2. Replay logs & frame latencies (30 Hz budget -> 33.3 ms)
    n_frames = 300
    ref_scores = np.clip(rng.uniform(0.15, 0.96, size=n_frames), 0.0, 1.0).astype(np.float64)
    gpu_rerun_scores = ref_scores + rng.uniform(-4e-5, 4e-5, size=n_frames)
    buggy_order_scores = ref_scores.copy()
    swap_idx = rng.choice(n_frames - 2, size=8, replace=False)
    buggy_order_scores[swap_idx] = np.clip(buggy_order_scores[swap_idx] + rng.choice([-0.22, 0.22], size=8), 0.0, 1.0)

    lat_v1 = rng.normal(18.5, 2.4, size=n_frames)
    lat_v1 = np.clip(lat_v1, 11.0, 29.0)

    # det-v2: trung bình ~27 ms (< 33.3 ms!), nhưng khung đông người vọt lên 38–46 ms (> 33.3 ms!)
    lat_v2 = rng.normal(24.5, 2.6, size=n_frames)
    n_spike = max(20, int(round(n_frames * variant["crowded_spike_ratio"])))
    spike_idx = rng.choice(n_frames, size=n_spike, replace=False)
    lat_v2[spike_idx] = rng.uniform(37.5, 47.0, size=n_spike)
    lat_v2 = np.clip(lat_v2, 16.0, 52.0)

    np.savez_compressed(
        out_dir / "replay_logs.npz",
        ref_scores=ref_scores,
        gpu_rerun_scores=gpu_rerun_scores,
        buggy_order_scores=buggy_order_scores,
        latencies_v1_ms=lat_v1,
        latencies_v2_ms=lat_v2,
    )

    # 3. Open-loop human trajectory windows (80 cửa sổ)
    # Người điều khiển thật trên lối đi phần lớn giảm tốc nhẹ hoặc giữ đà mượt theo lịch sử vận tốc 1.5 s qua -> EgoMLP có L2 thấp nhất!
    n_win = 80
    v_histories = np.zeros((n_win, 15), dtype=np.float64)
    obs_gaps = np.zeros(n_win, dtype=np.float64)
    obs_v_leads = np.zeros(n_win, dtype=np.float64)
    gt_future_x = np.zeros((n_win, 3), dtype=np.float64)

    for i in range(n_win):
        v0 = float(rng.uniform(1.15, 1.85))
        drift_a = float(rng.uniform(-0.22, -0.05))
        hist = [max(0.2, v0 - drift_a * (14 - k) * 0.1) for k in range(15)]
        v_histories[i] = hist
        # Phần lớn nhật ký thường ngày có vật phía trước ở khoảng 2.6–4.8 m (SafeRule sẽ phanh sớm hơn người thật -> L2 cao hơn!)
        obs_gaps[i] = float(rng.uniform(2.5, 4.6)) if i % 4 != 0 else 99.0
        obs_v_leads[i] = float(rng.uniform(0.6, 1.2))
        v_cur = hist[-1]
        x_cur = 0.0
        fut = []
        for step_i in range(1, 31):
            a_hum = 0.85 * (float(np.mean(hist[-10:])) - v_cur) - 0.14 * max(v_cur - 0.35, 0.0)
            v_cur = max(0.0, v_cur + a_hum * 0.1)
            x_cur += v_cur * 0.1
            hist.append(v_cur)
            if step_i in (10, 20, 30):
                fut.append(x_cur)
        gt_future_x[i] = fut

    np.savez_compressed(
        out_dir / "openloop_windows.npz",
        v_histories=v_histories,
        obs_gaps=obs_gaps,
        obs_v_leads=obs_v_leads,
        gt_future_x=gt_future_x,
    )

    # 4. 60 kịch bản vòng kín ghép cặp (paired rollouts) + dữ liệu sự kiện log đo độ bao phủ
    n_sc = 60
    sc_v_init = rng.uniform(1.55, 1.95, size=n_sc)
    sc_t_cut = rng.uniform(2.0, 3.6, size=n_sc)
    sc_gap_cut = rng.uniform(1.85, 3.35, size=n_sc)
    sc_v_lead = rng.uniform(0.0, 0.35, size=n_sc)
    # Đặt xe bám sau cách 1.9–2.5 m để khi phát lại cứng (replay) xe sau tông vào robot phanh sớm!
    sc_gap_rear = rng.uniform(1.85, 2.45, size=n_sc)
    sc_slice = np.array([0] * 24 + [3] * 18 + [1] * 18, dtype=np.int64)  # 0: day_clear, 3: night_rain, 1: occluded
    rng.shuffle(sc_slice)

    # Bỏ sót / phát hiện trễ của từng detector trên 60 kịch bản
    v1_missed = np.zeros(n_sc, dtype=bool)
    v1_delay = np.full(n_sc, 0.05, dtype=np.float64)
    nr_idx = np.where(sc_slice == 3)[0]
    v1_missed[nr_idx[: max(6, len(nr_idx) // 2)]] = True

    v2_missed = np.zeros(n_sc, dtype=bool)
    v2_delay = np.full(n_sc, 0.15, dtype=np.float64)  # det-v2 nặng hơn, trễ 150 ms
    occ_idx = np.where(sc_slice == 1)[0]
    if variant["primary_bottleneck"] == "perception":
        # Khi perception là nút thắt #1: det-v2 bỏ sót phần lớn ca khuất & đêm mưa nặng, trong khi khoảng cắt rộng hơn để PercMLP kịp dừng khi nhìn thấy
        v2_missed[occ_idx] = True
        v2_missed[nr_idx[:6]] = True
        sc_gap_cut = rng.uniform(2.55, 3.35, size=n_sc)
    else:
        # Khi planner là nút thắt #1: khoảng cắt sát 1.35–2.05 m khiến PercMLP phanh yếu đâm hàng loạt dù nhận thức đã thấy
        v2_missed[occ_idx[:3]] = True
        sc_gap_cut = rng.uniform(1.35, 2.05, size=n_sc)

    v2_patched_missed = np.zeros(n_sc, dtype=bool)
    v2_patched_missed[occ_idx[:1]] = True
    v2_patched_delay = np.full(n_sc, 0.05, dtype=np.float64)

    # Sự kiện khai thác từ nhật ký tự nhiên (90 đoạn): chỉ tập trung ở gap rộng (3.2–7.8 m) và tốc độ vừa (0.6–1.7 m/s),
    # để lại hơn một nửa số ô nguy hiểm (gap < 3 m, tốc độ > 1.5 m/s) trống rỗng!
    gap_bins = np.array([1.0, 2.2, 3.4, 4.8, 6.4, 8.0], dtype=np.float64)     # 5 cột
    speed_bins = np.array([0.5, 1.0, 1.5, 2.0, 2.5], dtype=np.float64)        # 4 hàng -> 20 ô
    log_gaps = rng.uniform(3.45, 7.85, size=90)
    log_speeds = rng.uniform(0.55, 1.95, size=90)
    logged_event_params = np.column_stack([log_gaps, log_speeds])

    # Nhóm 60 kịch bản thành 15 cụm cảnh (4 lượt tương quan / cụm) để dùng cho Scene-Cluster Bootstrap CI ở CP4
    cluster_id = np.repeat(np.arange(15, dtype=np.int64), 4)

    np.savez_compressed(
        out_dir / "scenarios.npz",
        v_init=sc_v_init,
        t_cut=sc_t_cut,
        gap_cut=sc_gap_cut,
        v_lead=sc_v_lead,
        gap_rear=sc_gap_rear,
        slice_id=sc_slice,
        cluster_id=cluster_id,
        v1_missed=v1_missed,
        v1_delay=v1_delay,
        v2_missed=v2_missed,
        v2_delay=v2_delay,
        v2_patched_missed=v2_patched_missed,
        v2_patched_delay=v2_patched_delay,
        gap_bins=gap_bins,
        speed_bins=speed_bins,
        logged_event_params=logged_event_params,
    )

    # 5. Ngưỡng cổng phát hành (chốt trước khi đo) và 3 phương án ứng viên
    win = variant["winning_candidate"]
    cand_patched_lat = 23.0 if win == "v2_staged_patch" else 39.0
    cand_patched_occ_delta = -0.005 if win == "v2_staged_patch" else -0.065

    candidates_payload = {
        "gate_thresholds": {
            "max_frame_drop_rate": 0.02,
            "max_slice_regression": 0.02,
            "min_wilson_low": 0.80,
            "max_grid_crash_rate": 0.12,
            "min_stress_200ms_success": 0.72,
            "rollback_slice_delta": -0.12,
            "rollback_crash_rate": 0.40,
        },
        "candidates": {
            "v2_monolith": {
                "description": "Gói v2 nguyên khối (det-v2 chưa tối ưu + PercMLP học bắt chước)",
                "planner": "PercMLP",
                "det_mode": "v2",
                "frame_drop_rate_override": None,
                "min_slice_delta_override": None,
            },
            "v2_dagger_only": {
                "description": "Đã sửa planner bằng DAgger (PercMLP_plus) nhưng giữ nguyên det-v2 bị trễ và tụt nhóm khuất",
                "planner": "PercMLP_plus",
                "det_mode": "v2",
                "frame_drop_rate_override": None,
                "min_slice_delta_override": None,
            },
            "v2_staged_patch": {
                "description": "Bản sửa tách khối: PercMLP_plus + det-v2 đã bổ sung cảnh khuất & lượng tử hoá giảm trễ < 25 ms",
                "planner": "PercMLP_plus",
                "det_mode": "v2_patched",
                "frame_drop_rate_override": 0.005 if cand_patched_lat < 30.0 else 0.14,
                "min_slice_delta_override": cand_patched_occ_delta,
            },
        },
    }
    (out_dir / "candidates.json").write_text(
        json.dumps(candidates_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    files = ("manifests.json", "replay_logs.npz", "openloop_windows.npz", "scenarios.npz", "candidates.json")
    hashes = {f: hashlib.sha256((out_dir / f).read_bytes()).hexdigest() for f in files}
    meta = {
        "mshv": mshv,
        "generator_version": GENERATOR_VERSION,
        "files_sha256": hashes,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta
