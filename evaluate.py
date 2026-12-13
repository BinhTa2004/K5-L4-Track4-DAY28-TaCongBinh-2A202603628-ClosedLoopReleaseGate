"""Chấm công khai lab t4d28 (CONVENTIONS mục 6.1).

Chạy lại hàm của học viên trên dữ liệu kiểm thử độc lập, không đọc results/ có sẵn.

    python evaluate.py [--submission .] [--out results/score_public.json] [--profile core|full]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

import numpy as np  # noqa: E402

LAB_ID, VERSION = "t4d28", "1.0.0"
MODULES = ("replay", "open_vs_closed", "scenarios", "diagnosis", "release_gate")
FIX_NAMES = {
    "B1": ("replay", "realtime_drop_rate"),
    "B2": ("open_vs_closed", "closed_loop_score"),
    "B3": ("diagnosis", "rule_of_three_upper_bound"),
    "B4": ("release_gate", "stress_degradation_drop"),
}

# Tổng D_MAX = 70.0 (R1–R4 + R6 = 45.0 điểm nền tảng rõ ràng; R5 = 25.0 điểm gồm 15.0 điểm Thử thách mở trên Release Pack E1–E5!)
CRITERIA = [
    ("R1.validate_manifest", "R1", 2.0),
    ("R1.compare_replay_outputs", "R1", 2.0),
    ("R1.perception_slice_diff", "R1", 3.0),
    ("R2.open_loop_ade", "R2", 2.0),
    ("R2.rank_reversal_summary", "R2", 3.0),
    ("R2.sim_rank_reversal", "R2", 3.0),
    ("R3.min_ttc", "R3", 2.0),
    ("R3.scenario_grid_coverage", "R3", 3.0),
    ("R3.compare_agent_modes", "R3", 2.0),
    ("R3.find_failure_boundary", "R3", 4.0),
    ("R4.wilson_interval", "R4", 2.0),
    ("R4.paired_rollout_diff", "R4", 2.0),
    ("R4.scene_cluster_bootstrap_ci", "R4", 3.0),
    ("R4.oracle_bottleneck", "R4", 4.0),
    ("R5.evaluate_release_gate", "R5", 4.0),
    ("R5.choose_release_plan", "R5", 3.0),
    ("R5.tune_safety_shield", "R5", 3.0),
    ("R5.open_challenge_release", "R5", 15.0),
    ("R6.B1", "R6", 2.0),
    ("R6.B2", "R6", 2.0),
    ("R6.B3", "R6", 2.0),
    ("R6.B4", "R6", 2.0),
]
D_MAX = sum(p for _, _, p in CRITERIA)


class _ExecutionError(str):
    """Lỗi thực thi hoặc import."""


def _err(exc: Exception) -> str:
    if isinstance(exc, NotImplementedError):
        return f"chưa làm: {exc}"
    return _ExecutionError(f"{type(exc).__name__}: {exc}")


def load_starter(starter_dir: Path) -> dict:
    for name in list(sys.modules):
        if name == "starter" or name.startswith("starter."):
            del sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        "starter",
        starter_dir / "__init__.py",
        submodule_search_locations=[str(starter_dir)],
    )
    pkg = importlib.util.module_from_spec(spec)
    sys.modules["starter"] = pkg
    spec.loader.exec_module(pkg)
    mods = {}
    for m in MODULES:
        try:
            mods[m] = importlib.import_module(f"starter.{m}")
        except Exception as exc:
            mods[m] = exc
    return mods


def load_given(ref_starter_dir: Path) -> dict:
    saved = {k: v for k, v in sys.modules.items() if k == "starter" or k.startswith("starter.")}
    ref = load_starter(ref_starter_dir)
    given = {b: getattr(ref[m], fn) for b, (m, fn) in FIX_NAMES.items()}
    given["ref_mods"] = ref
    for name in list(sys.modules):
        if name == "starter" or name.startswith("starter."):
            del sys.modules[name]
    sys.modules.update(saved)
    return given


def _with_patched_fixes(mods: dict, given: dict | None):
    class _Ctx:
        def __enter__(self):
            self.saved = []
            if given:
                for b, (m_name, fn_name) in FIX_NAMES.items():
                    mod = mods.get(m_name)
                    if not isinstance(mod, Exception) and b in given:
                        self.saved.append((mod, fn_name, getattr(mod, fn_name)))
                        setattr(mod, fn_name, given[b])
            return self

        def __exit__(self, *exc):
            for mod, fn_name, old_fn in self.saved:
                setattr(mod, fn_name, old_fn)

    return _Ctx()


def frac_points(npass: int, n: int) -> float:
    r = npass / n if n else 0.0
    return 1.0 if r >= 1.0 else 0.75 if r >= 0.8 else 0.5 if r >= 0.5 else 0.0


def eval_unit_criteria(mods: dict, seed_offset: int, results: dict, given: dict | None = None) -> None:
    # R6: kiểm tra trực tiếp 3 lỗi cài sẵn B1, B2, B3
    # B1: realtime_drop_rate khi trung bình < 33.3 ms nhưng có 25% khung vọt lên 42 ms
    try:
        m = mods["replay"]
        if isinstance(m, Exception):
            raise m
        lats = np.array([20.0, 22.0, 24.0, 42.0])  # trung bình = 27.0 ms < 33.3 ms, nhưng rớt 1/4 = 0.25!
        dr = float(m.realtime_drop_rate(lats, budget_ms=33.3))
        ok = abs(dr - 0.25) <= 1e-6
        results["R6.B1"] = (1.0 if ok else 0.0, f"drop_rate={dr:.3f}", "0.250 (1/4 khung vượt 33.3 ms)",
                            None if ok else "không được so độ trễ trung bình với 33.3 ms; phải đếm từng khung vượt ngân sách")
    except Exception as exc:
        results["R6.B1"] = (0.0, "lỗi", "0.250", _err(exc))

    # B2: closed_loop_score nhân 0 khi va chạm
    try:
        m = mods["open_vs_closed"]
        if isinstance(m, Exception):
            raise m
        s_crash = float(m.closed_loop_score({"progress": 0.90, "collided": True, "stop_line_violations": 0, "near_misses": 0, "hard_brakes": 0}))
        s_slide38 = float(m.closed_loop_score({"progress": 0.90, "collided": False, "stop_line_violations": 1, "near_misses": 0, "hard_brakes": 0}))
        ok = abs(s_crash - 0.0) <= 1e-6 and abs(s_slide38 - 0.63) <= 1e-6
        results["R6.B2"] = (1.0 if ok else 0.0, f"crash={s_crash:.2f}, slide38={s_slide38:.2f}", "crash=0.00, slide38=0.63",
                            None if ok else "va chạm phải nhân hệ số 0 (điểm = 0.0), không phải chỉ trừ 0.25")
    except Exception as exc:
        results["R6.B2"] = (0.0, "lỗi", "crash=0.00, slide38=0.63", _err(exc))

    # B3: rule_of_three_upper_bound (0 va chạm trên 30 lượt -> p_max ≈ 0.0950)
    try:
        m = mods["diagnosis"]
        if isinstance(m, Exception):
            raise m
        p30 = float(m.rule_of_three_upper_bound(30, alpha=0.05))
        exp30 = 1.0 - (0.05 ** (1.0 / 30.0))
        ok = abs(p30 - exp30) <= 1e-4
        results["R6.B3"] = (1.0 if ok else 0.0, f"p_max(30)={p30:.4f}", f"{exp30:.4f} (~9.5%)",
                            None if ok else "0 va chạm trên N lượt không có nghĩa p_max = 0; dùng 1 - alpha**(1/N)")
    except Exception as exc:
        results["R6.B3"] = (0.0, "lỗi", "0.0950", _err(exc))

    # B4: stress_degradation_drop (0.90 -> 0.58 => drop = +0.32)
    try:
        m = mods["release_gate"]
        if isinstance(m, Exception):
            raise m
        drp = float(m.stress_degradation_drop(0.90, 0.58))
        ok = abs(drp - 0.32) <= 1e-6
        results["R6.B4"] = (1.0 if ok else 0.0, f"drop={drp:+.3f}", "+0.320 (success_0ms - success_200ms)",
                            None if ok else "dấu stress_degradation_drop bị ngược (tụt hiệu năng phải mang dấu dương)")
    except Exception as exc:
        results["R6.B4"] = (0.0, "lỗi", "+0.320", _err(exc))

    with _with_patched_fixes(mods, given):
        # R1.validate_manifest
        try:
            m = mods["replay"]
            if isinstance(m, Exception):
                raise m
            full = {"run_id": "r1", "log_sha256": "a", "code_commit": "b", "model_sha256": "c", "calib_id": "cal", "seed": 0}
            bad = {"run_id": "r1", "log_sha256": "  ", "code_commit": "b", "seed": 0}
            r_ok = m.validate_manifest(full)
            r_bad = m.validate_manifest(bad)
            ok = r_ok["valid"] is True and r_ok["missing"] == [] and r_bad["valid"] is False and r_bad["missing"] == ["log_sha256", "model_sha256", "calib_id"]
            results["R1.validate_manifest"] = (1.0 if ok else 0.0, f"missing={r_bad['missing']}", "['log_sha256', 'model_sha256', 'calib_id']",
                                               None if ok else "sai kiểm tra trường thiếu hoặc chuỗi rỗng")
        except Exception as exc:
            results["R1.validate_manifest"] = (0.0, "lỗi", "bắt đúng trường thiếu", _err(exc))

        # R1.compare_replay_outputs
        try:
            m = mods["replay"]
            if isinstance(m, Exception):
                raise m
            ref = np.array([0.5, 0.8, 0.2, 0.9])
            c1 = m.compare_replay_outputs(ref, ref + np.array([1e-5, -5e-5, 0.0, 2e-5]), atol=1e-4)
            c2 = m.compare_replay_outputs(ref, np.array([0.5, 0.6, 0.2, 0.9]), atol=1e-4)
            ok = c1["within_tol"] is True and c2["within_tol"] is False and abs(c2["max_abs_diff"] - 0.2) <= 1e-6 and abs(c2["mismatch_ratio"] - 0.25) <= 1e-6
            results["R1.compare_replay_outputs"] = (1.0 if ok else 0.0, f"tol=({c1['within_tol']}, {c2['within_tol']}), ratio={c2['mismatch_ratio']:.2f}",
                                                    "(True, False), ratio=0.25", None if ok else "sai so khớp dung sai")
        except Exception as exc:
            results["R1.compare_replay_outputs"] = (0.0, "lỗi", "(True, False), ratio=0.25", _err(exc))

        # R1.perception_slice_diff
        try:
            m = mods["replay"]
            if isinstance(m, Exception):
                raise m
            d = m.perception_slice_diff(
                {"day_clear": 0.93, "day_occluded": 0.76, "night_rain": 0.40},
                {"day_clear": 0.92, "day_occluded": 0.69, "night_rain": 0.85},
                max_regression=0.02,
            )
            ok = d["regressed_slices"] == ["day_occluded"] and abs(d["min_delta"] - (-0.07)) <= 1e-6
            results["R1.perception_slice_diff"] = (1.0 if ok else 0.0, f"regressed={d['regressed_slices']}, min={d['min_delta']:+.2f}",
                                                   "['day_occluded'], min=-0.07", None if ok else "sai phát hiện lát cắt suy giảm")
        except Exception as exc:
            results["R1.perception_slice_diff"] = (0.0, "lỗi", "['day_occluded']", _err(exc))

        # R2.open_loop_ade
        try:
            m = mods["open_vs_closed"]
            if isinstance(m, Exception):
                raise m
            p = np.array([[1.0, 2.0, 3.0], [2.0, 4.0, 6.0]])
            g = np.array([[1.2, 2.4, 3.6], [2.0, 3.7, 5.4]])
            ade = float(m.open_loop_ade(p, g))
            ok = abs(ade - 0.35) <= 1e-6
            results["R2.open_loop_ade"] = (1.0 if ok else 0.0, f"ADE={ade:.3f}", "0.350", None if ok else "sai công thức ADE")
        except Exception as exc:
            results["R2.open_loop_ade"] = (0.0, "lỗi", "0.350", _err(exc))

        # R2.rank_reversal_summary
        try:
            m = mods["open_vs_closed"]
            if isinstance(m, Exception):
                raise m
            ol = {"EgoMLP": 0.20, "PercMLP": 0.35, "SafeRule": 0.80, "ConstVel": 1.40}
            cl = {"EgoMLP": 0.40, "PercMLP": 0.70, "SafeRule": 0.95, "ConstVel": 0.05}
            rv = m.rank_reversal_summary(ol, cl)
            ok = (rv["open_loop_winner"] == "EgoMLP" and rv["closed_loop_winner"] == "SafeRule"
                  and rv["winner_reversed"] is True and abs(rv["spearman_goodness_corr"] - 0.20) <= 1e-5)
            results["R2.rank_reversal_summary"] = (1.0 if ok else 0.0, f"OL={rv['open_loop_winner']}, CL={rv['closed_loop_winner']}, rho={rv['spearman_goodness_corr']:.2f}",
                                                   "OL=EgoMLP, CL=SafeRule, rho=0.20", None if ok else "sai thứ tự xếp hạng hoặc tương quan Spearman")
        except Exception as exc:
            results["R2.rank_reversal_summary"] = (0.0, "lỗi", "OL=EgoMLP, CL=SafeRule", _err(exc))

        # R3.min_ttc
        try:
            m = mods["scenarios"]
            if isinstance(m, Exception):
                raise m
            t1 = float(m.min_ttc(np.array([6.0, 3.0, 4.0]), np.array([2.0, 2.0, 1.0]), np.array([0.5, 0.5, 1.5])))
            t2 = float(m.min_ttc(np.array([4.0, 5.0]), np.array([1.0, 1.0]), np.array([1.5, 2.0])))
            t3 = float(m.min_ttc(np.array([2.0, -0.1]), np.array([2.0, 2.0]), np.array([0.0, 0.0])))
            ok = abs(t1 - 2.0) <= 1e-6 and math.isinf(t2) and t3 == 0.0
            results["R3.min_ttc"] = (1.0 if ok else 0.0, f"t1={t1:.2f}, inf={math.isinf(t2)}, crash={t3:.1f}",
                                     "t1=2.00, inf=True, crash=0.0", None if ok else "sai công thức TTC hoặc ca biên không tiến gần / đã va chạm")
        except Exception as exc:
            results["R3.min_ttc"] = (0.0, "lỗi", "t1=2.00, inf=True, crash=0.0", _err(exc))

        # R3.scenario_grid_coverage
        try:
            m = mods["scenarios"]
            if isinstance(m, Exception):
                raise m
            # 50 sự kiện nhưng đều nằm gọn trong 2 ô của lưới 3x2 = 6 ô -> độ bao phủ 2/6 = 1/3
            pts = np.vstack([np.tile([1.5, 0.8], (30, 1)), np.tile([4.5, 1.8], (20, 1))])
            cov = m.scenario_grid_coverage(pts, np.array([1.0, 2.0, 3.0, 5.0]), np.array([0.5, 1.2, 2.0]))
            ok = cov["total_cells"] == 6 and cov["covered_cells"] == 2 and cov["empty_cells"] == 4 and abs(cov["coverage_ratio"] - 2.0 / 6.0) <= 1e-6
            results["R3.scenario_grid_coverage"] = (1.0 if ok else 0.0, f"covered={cov['covered_cells']}/{cov['total_cells']}",
                                                    "covered=2/6 (33.3%)", None if ok else "độ bao phủ phải đếm số ô có dữ liệu, không đếm số đoạn log")
        except Exception as exc:
            results["R3.scenario_grid_coverage"] = (0.0, "lỗi", "covered=2/6", _err(exc))

        # R3.compare_agent_modes
        try:
            m = mods["scenarios"]
            if isinstance(m, Exception):
                raise m
            rep_e = [{"collided": True, "rear_collision": True}, {"collided": True, "rear_collision": False}, {"collided": False, "rear_collision": False}]
            rea_e = [{"collided": False, "rear_collision": False}, {"collided": True, "rear_collision": False}, {"collided": False, "rear_collision": False}]
            cmp_a = m.compare_agent_modes(rep_e, rea_e)
            ok = cmp_a["replay_total_collisions"] == 2 and cmp_a["reactive_total_collisions"] == 1 and cmp_a["false_rear_collisions_removed"] == 1
            results["R3.compare_agent_modes"] = (1.0 if ok else 0.0, f"removed={cmp_a['false_rear_collisions_removed']}",
                                                 "removed=1", None if ok else "sai thống kê va chạm đuôi giả")
        except Exception as exc:
            results["R3.compare_agent_modes"] = (0.0, "lỗi", "removed=1", _err(exc))

        # R3.find_failure_boundary
        try:
            m = mods["scenarios"]
            if isinstance(m, Exception):
                raise m
            def _toy_sim(planner, sc, extra_delay_s=0.0):
                # Va chạm nếu gap_cut < 2.0 + 4.0 * extra_delay_s
                return {"collided": sc["gap_cut"] < 2.0 + 4.0 * extra_delay_s}
            fb = m.find_failure_boundary("toy", np.array([1.5, 2.0, 2.5, 3.0]), np.array([0.0, 100.0, 300.0]), _toy_sim)
            ok = (fb["crash_matrix"].shape == (3, 4)
                  and fb["critical_gaps"][0] == 2.0 and fb["critical_gaps"][1] == 2.5 and math.isinf(fb["critical_gaps"][2]))
            results["R3.find_failure_boundary"] = (1.0 if ok else 0.0, f"crit={fb['critical_gaps']}", "[2.0, 2.5, inf]",
                                                   None if ok else "sai quét biên khoảng hở an toàn tối thiểu")
        except Exception as exc:
            results["R3.find_failure_boundary"] = (0.0, "lỗi", "[2.0, 2.5, inf]", _err(exc))

        # R4.wilson_interval
        try:
            m = mods["diagnosis"]
            if isinstance(m, Exception):
                raise m
            lo50, hi50 = m.wilson_interval(50, 50, z=1.96)
            lo45, hi45 = m.wilson_interval(45, 50, z=1.96)
            # Slide 46: 50/50 -> [0.9289, 1.0000]; 45/50 -> [0.7864, 0.9565]
            ok = abs(lo50 - 0.9289) <= 2e-3 and abs(hi50 - 1.0) <= 1e-6 and abs(lo45 - 0.7864) <= 2e-3 and abs(hi45 - 0.9565) <= 2e-3
            results["R4.wilson_interval"] = (1.0 if ok else 0.0, f"50/50=[{lo50:.3f}, {hi50:.3f}], 45/50=[{lo45:.3f}, {hi45:.3f}]",
                                             "50/50≈[0.929, 1.000], 45/50≈[0.786, 0.957] (Slide 46)", None if ok else "sai công thức khoảng tin cậy Wilson")
        except Exception as exc:
            results["R4.wilson_interval"] = (0.0, "lỗi", "khớp công thức Wilson Slide 45–46", _err(exc))

        # R4.paired_rollout_diff
        try:
            m = mods["diagnosis"]
            if isinstance(m, Exception):
                raise m
            # Slide 44: 50 cặp -> both_pass=38, v1_only=3, v2_only=7, both_fail=2 -> discordant=10, net_gain=+0.08
            v1p = np.array([True] * 38 + [True] * 3 + [False] * 7 + [False] * 2)
            v2p = np.array([True] * 38 + [False] * 3 + [True] * 7 + [False] * 2)
            pr = m.paired_rollout_diff(v1p, v2p)
            ok = (pr["both_pass"] == 38 and pr["v1_only"] == 3 and pr["v2_only"] == 7
                  and pr["both_fail"] == 2 and pr["discordant_pairs"] == 10 and abs(pr["net_gain_rate"] - 0.08) <= 1e-6)
            results["R4.paired_rollout_diff"] = (1.0 if ok else 0.0, f"discordant={pr['discordant_pairs']}, gain={pr['net_gain_rate']:+.2f}",
                                                 "discordant=10, gain=+0.08 (Slide 44)", None if ok else "sai bảng ghép cặp 2×2")
        except Exception as exc:
            results["R4.paired_rollout_diff"] = (0.0, "lỗi", "discordant=10, gain=+0.08", _err(exc))

        # R4.scene_cluster_bootstrap_ci
        try:
            m = mods["diagnosis"]
            if isinstance(m, Exception):
                raise m
            # 10 cụm: 7 cụm toàn đạt (4/4), 3 cụm toàn trượt (0/4) -> tỷ lệ 0.70 nhưng phương sai theo cụm rộng hơn nhiều so với 40 mẫu độc lập!
            ep_s = np.array([1] * 28 + [0] * 12, dtype=float)
            cids = np.repeat(np.arange(10), 4)
            lo_b, hi_b = m.scene_cluster_bootstrap_ci(ep_s, cids, n_boot=500, seed=42)
            lo_b2, hi_b2 = m.scene_cluster_bootstrap_ci(ep_s, cids, n_boot=500, seed=42)
            ok = (abs(lo_b - lo_b2) <= 1e-9 and abs(hi_b - hi_b2) <= 1e-9
                  and 0.30 <= lo_b <= 0.55 and 0.85 <= hi_b <= 1.0 and (hi_b - lo_b) > 0.35)
            results["R4.scene_cluster_bootstrap_ci"] = (1.0 if ok else 0.0, f"CI=[{lo_b:.3f}, {hi_b:.3f}] (width={hi_b - lo_b:.2f})",
                                                        "tất định theo seed, độ rộng cụm > 0.35", None if ok else "sai bootstrap theo cụm cảnh (có thể đang resample từng lượt độc lập)")
        except Exception as exc:
            results["R4.scene_cluster_bootstrap_ci"] = (0.0, "lỗi", "width > 0.35", _err(exc))

        # R5.evaluate_release_gate
        try:
            m = mods["release_gate"]
            if isinstance(m, Exception):
                raise m
            th = {
                "max_frame_drop_rate": 0.02, "max_slice_regression": 0.02,
                "min_wilson_low": 0.80, "max_grid_crash_rate": 0.12,
                "min_stress_200ms_success": 0.72, "rollback_slice_delta": -0.12, "rollback_crash_rate": 0.40,
            }
            ev_ok = {"manifest_valid": True, "replay_within_tol": True, "frame_drop_rate": 0.01,
                     "min_slice_delta": -0.01, "closed_loop_wilson_low": 0.88, "reactive_grid_crash_rate": 0.03, "stress_200ms_success": 0.85}
            ev_hold = {**ev_ok, "frame_drop_rate": 0.14, "min_slice_delta": -0.06}
            ev_rb = {**ev_ok, "reactive_grid_crash_rate": 0.75}
            g_ok = m.evaluate_release_gate(ev_ok, th)
            g_hold = m.evaluate_release_gate(ev_hold, th)
            g_rb = m.evaluate_release_gate(ev_rb, th)
            ok = (g_ok["decision"] == "PROMOTE" and g_ok["passed_all"] is True
                  and g_hold["decision"] == "HOLD" and set(g_hold["failed_rules"]) == {"R2_realtime_latency", "R3_slice_non_regression"}
                  and g_rb["decision"] == "ROLLBACK")
            results["R5.evaluate_release_gate"] = (1.0 if ok else 0.0, f"({g_ok['decision']}, {g_hold['decision']}, {g_rb['decision']})",
                                                   "(PROMOTE, HOLD, ROLLBACK)", None if ok else "sai quy tắc cổng hoặc phân nhánh PROMOTE/HOLD/ROLLBACK")
        except Exception as exc:
            results["R5.evaluate_release_gate"] = (0.0, "lỗi", "(PROMOTE, HOLD, ROLLBACK)", _err(exc))


def eval_open_challenge(mods: dict, pack_zip: Path | None, datasets: list[tuple[str, Path, dict]], results: dict) -> None:
    """Chấm phân bậc liên tục (0..15 điểm) cho hàm điều khiển mở `safe_policy_action(obs)` trên Release Pack E1–E5."""
    from lib import sim
    from lib.io import load_pack

    rg = mods["release_gate"]
    if isinstance(rg, Exception):
        results["R5.open_challenge_release"] = (0.0, "lỗi", "safe_policy_action an toàn & tiến độ tốt trên Release Pack", _err(rg))
        return

    def _score_suite(name: str, scs: list[dict]) -> tuple[float, str]:
        scores, crashes = [], 0
        for sc in scs:
            ep = sim.run_custom_policy_episode(rg.safe_policy_action, sc)
            if ep["collided"]:
                crashes += 1
                scores.append(0.0)
            else:
                s = float(ep["progress"]) * (0.8 ** int(ep["near_misses"])) * (0.9 ** int(ep["hard_brakes"]))
                scores.append(s)
        mean_sc = float(np.mean(scores)) if scores else 0.0
        cr = float(crashes / len(scs)) if scs else 0.0
        # Thang phân bậc liên tục: mean_score từ 0.45 -> 0.98 ánh xạ [0..1], trừ thêm 0.5 * crash_rate
        frac = float(np.clip((mean_sc - 0.45) / (0.98 - 0.45) - 0.5 * cr, 0.0, 1.0))
        return frac, f"{name}: score={mean_sc:.2f}, crash={cr*100:.0f}% → {frac*100:.0f}%"

    fracs, notes = [], []
    err = None
    try:
        if pack_zip is not None and Path(pack_zip).is_file():
            with zipfile.ZipFile(pack_zip, "r") as zf:
                mf = json.loads(zf.read("pack_manifest.json").decode("utf-8"))
                for sname in mf["suites"]:
                    scs = json.loads(zf.read(f"{sname}.json").decode("utf-8"))
                    fr, note = _score_suite(sname, scs)
                    fracs.append(fr)
                    notes.append(note)
        else:
            for name, path, _ in datasets:
                pk = load_pack(path)
                S = pk.scenarios
                scs = [{"v_init": float(S["v_init"][i]), "t_cut": float(S["t_cut"][i]), "gap_cut": float(S["gap_cut"][i]),
                        "v_lead": float(S["v_lead"][i]), "gap_rear": float(S["gap_rear"][i]), "seed": i}
                       for i in range(min(20, len(S["v_init"])))]
                fr, note = _score_suite(name, scs)
                fracs.append(fr)
                notes.append(note)
    except Exception as exc:
        err = _err(exc)

    mean_frac = float(np.mean(fracs)) if fracs else 0.0
    label = "Release Pack E1–E5" if (pack_zip and Path(pack_zip).is_file()) else "Preview công khai (chấm chính thức bằng --pack cuối buổi)"
    results["R5.open_challenge_release"] = (mean_frac, "; ".join(notes) if notes else "lỗi", f"Điểm phân bậc liên tục trên {label}", err)


def eval_datasets(mods: dict, datasets: list[tuple[str, Path, dict]], results: dict, given: dict | None = None, pack_zip: Path | None = None) -> None:
    from lib import sim
    from lib.io import load_pack

    ref_mods = given.get("ref_mods") if given else None
    rev_ok = orc_ok = plan_ok = shield_ok = 0
    rev_meas, orc_meas, plan_meas, shield_meas = [], [], [], []
    err_r2 = err_r4 = err_r5 = err_shield = None

    # B4: stress_degradation_drop (0.90 -> 0.58 => drop = +0.32)
    try:
        m = mods["release_gate"]
        if isinstance(m, Exception):
            raise m
        drp = float(m.stress_degradation_drop(0.90, 0.58))
        ok = abs(drp - 0.32) <= 1e-6
        results["R6.B4"] = (1.0 if ok else 0.0, f"drop={drp:+.3f}", "+0.320 (success_0ms - success_200ms)",
                            None if ok else "dấu stress_degradation_drop bị ngược (tụt hiệu năng phải mang dấu dương)")
    except Exception as exc:
        results["R6.B4"] = (0.0, "lỗi", "+0.320", _err(exc))

    with _with_patched_fixes(mods, given):
        for name, path, truth in datasets:
            pack = load_pack(path)
            S = pack.scenarios
            sc_list = [
                {"v_init": float(S["v_init"][i]), "t_cut": float(S["t_cut"][i]), "gap_cut": float(S["gap_cut"][i]),
                 "v_lead": float(S["v_lead"][i]), "gap_rear": float(S["gap_rear"][i])}
                for i in range(len(S["v_init"]))
            ]

            # R2.sim_rank_reversal
            try:
                ovc = mods["open_vs_closed"]
                if isinstance(ovc, Exception):
                    raise ovc
                ol_l2, cl_sc = {}, {}
                for pl in sim.PLANNER_NAMES:
                    preds = np.array([
                        sim.predict_openloop_window(pl, pack.openloop["v_histories"][i], float(pack.openloop["obs_gaps"][i]), float(pack.openloop["obs_v_leads"][i]))
                        for i in range(len(pack.openloop["v_histories"]))
                    ])
                    ol_l2[pl] = ovc.open_loop_ade(preds, pack.openloop["gt_future_x"])
                    eps = [sim.run_episode(pl, sc, follower_mode="reactive") for sc in sc_list]
                    cl_sc[pl] = float(np.mean([ovc.closed_loop_score(e) for e in eps]))
                rv = ovc.rank_reversal_summary(ol_l2, cl_sc)
                passed = rv["open_loop_winner"] == "EgoMLP" and rv["closed_loop_winner"] in ("PercMLP_plus", "SafeRule") and rv["winner_reversed"] is True
                rev_ok += int(passed)
                rev_meas.append(f"{name}: {rv['open_loop_winner']}→{rv['closed_loop_winner']}")
            except Exception as exc:
                err_r2 = err_r2 or _err(exc)
                rev_meas.append(f"{name}: lỗi")

            # R4.oracle_bottleneck (trên từng bộ dữ liệu, nút thắt #1 phải khớp đúng primary_bottleneck của bộ đó)
            try:
                dg = mods["diagnosis"]
                if isinstance(dg, Exception):
                    raise dg
                base_r = float(np.mean([sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=bool(S["v2_missed"][i]))["success"] for i in range(len(sc_list))]))
                o_perc = float(np.mean([sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=False)["success"] for i in range(len(sc_list))]))
                o_plan = float(np.mean([sim.run_episode("SafeRule", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=bool(S["v2_missed"][i]))["success"] for i in range(len(sc_list))]))
                o_del = float(np.mean([sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=0.0, det_missed=bool(S["v2_missed"][i]))["success"] for i in range(len(sc_list))]))
                att = dg.oracle_bottleneck_attribution(base_r, {"perception": o_perc, "planner": o_plan, "delay": o_del})
                exp_bn = truth.get("primary_bottleneck")
                passed = (att["top_bottleneck"] == exp_bn) if exp_bn else (att["top_bottleneck"] in ("perception", "planner") and att["top_gain"] > 0.20)
                orc_ok += int(passed)
                orc_meas.append(f"{name}: {att['top_bottleneck']}(+{att['top_gain']:.2f})")
            except Exception as exc:
                err_r4 = err_r4 or _err(exc)
                orc_meas.append(f"{name}: lỗi")

            # R5.choose_release_plan (cô lập khỏi lỗi CP1/CP4 bằng ref_mods khi chạy grader ẩn)
            try:
                rg = mods["release_gate"]
                if isinstance(rg, Exception):
                    raise rg
                rp_mod = ref_mods["replay"] if ref_mods else mods["replay"]
                dg_mod = ref_mods["diagnosis"] if ref_mods else mods["diagnosis"]
                for dep in (rp_mod, dg_mod):
                    if isinstance(dep, Exception):
                        raise dep

                th = pack.candidates["gate_thresholds"]
                m_ok = rp_mod.validate_manifest(pack.manifests["valid_manifest"])
                tol_g = rp_mod.compare_replay_outputs(pack.replay["ref_scores"], pack.replay["gpu_rerun_scores"], atol=1e-4)
                drop_v2 = rp_mod.realtime_drop_rate(pack.replay["latencies_v2_ms"])
                sdiff = rp_mod.perception_slice_diff(pack.manifests["v1_slice_recalls"], pack.manifests["v2_slice_recalls"])

                grid_gaps = np.array([1.4, 1.8, 2.2, 2.6, 3.0, 3.4])
                grid_delays_ms = np.array([0.0, 75.0, 150.0, 225.0, 300.0])
                creports = {}
                for cname, cfg in pack.candidates["candidates"].items():
                    pl = cfg["planner"]
                    dmode = cfg["det_mode"]
                    d_arr = S["v2_patched_delay"] if dmode == "v2_patched" else S["v2_delay"]
                    m_arr = S["v2_patched_missed"] if dmode == "v2_patched" else S["v2_missed"]
                    passes = [sim.run_episode(pl, sc_list[i], det_detect_delay_s=float(d_arr[i]), det_missed=bool(m_arr[i]))["success"] for i in range(len(sc_list))]
                    w_lo, _ = dg_mod.wilson_interval(int(sum(passes)), len(passes))
                    s200 = float(np.mean([sim.run_episode(pl, sc_list[i], extra_delay_s=0.20, det_detect_delay_s=float(d_arr[i]), det_missed=bool(m_arr[i]))["success"] for i in range(len(sc_list))]))
                    g_cr = float(np.mean([1.0 if sim.run_episode(pl, {"v_init": 1.85, "t_cut": 2.0, "gap_cut": float(gp), "v_lead": 0.05}, extra_delay_s=dl / 1000.0)["collided"] else 0.0 for dl in grid_delays_ms for gp in grid_gaps]))
                    ev = {
                        "manifest_valid": m_ok["valid"],
                        "replay_within_tol": tol_g["within_tol"],
                        "frame_drop_rate": cfg["frame_drop_rate_override"] if cfg["frame_drop_rate_override"] is not None else drop_v2,
                        "min_slice_delta": cfg["min_slice_delta_override"] if cfg["min_slice_delta_override"] is not None else sdiff["min_delta"],
                        "closed_loop_wilson_low": w_lo,
                        "reactive_grid_crash_rate": g_cr,
                        "stress_200ms_success": s200,
                    }
                    creports[cname] = {"gate": rg.evaluate_release_gate(ev, th), "closed_loop_wilson_low": w_lo}

                plan = rg.choose_release_plan(creports)
                exp_win = truth.get("winning_candidate", "v2_staged_patch")
                passed = plan["selected_candidate"] == exp_win
                plan_ok += int(passed)
                plan_meas.append(f"{name}: {plan['selected_candidate']}({plan['action']})")
            except Exception as exc:
                err_r5 = err_r5 or _err(exc)
                plan_meas.append(f"{name}: lỗi")

            # R5.tune_safety_shield: tinh chỉnh trên 24 kịch bản đầu, đánh giá trên 36 kịch bản giữ lại (held-out)
            try:
                rg = mods["release_gate"]
                if isinstance(rg, Exception):
                    raise rg
                sh = rg.tune_safety_shield(sc_list[:24], sim.run_episode)
                ttc_s = float(sh["shield_ttc_s"])
                brk_s = float(sh["shield_brake"])
                eval_eps = [sim.run_episode("PercMLP", sc, follower_mode="reactive", shield_ttc_s=ttc_s, shield_brake=brk_s) for sc in sc_list[24:]]
                cr_ev = float(np.mean([1.0 if e["collided"] else 0.0 for e in eval_eps]))
                sc_ev = float(np.mean([0.0 if e["collided"] else e["progress"] * (0.8 ** e["near_misses"]) * (0.9 ** e["hard_brakes"]) for e in eval_eps]))
                passed = cr_ev <= 0.03 and sc_ev >= 0.80
                shield_ok += int(passed)
                shield_meas.append(f"{name}: ttc={ttc_s}, crash={cr_ev:.2f}, score={sc_ev:.2f}")
            except Exception as exc:
                err_shield = err_shield or _err(exc)
                shield_meas.append(f"{name}: lỗi")

    n = len(datasets)
    results["R2.sim_rank_reversal"] = (frac_points(rev_ok, n), "; ".join(rev_meas), f"Đảo ngược EgoMLP → SafeRule/PercMLP_plus trên {n} bộ", err_r2)
    results["R4.oracle_bottleneck"] = (frac_points(orc_ok, n), "; ".join(orc_meas), f"Tìm đúng nút thắt #1 bằng Oracle Substitution trên {n} bộ", err_r4)
    results["R5.choose_release_plan"] = (frac_points(plan_ok, n), "; ".join(plan_meas), f"Chọn đúng phương án phát hành đạt cổng trên {n} bộ", err_r5)
    results["R5.tune_safety_shield"] = (frac_points(shield_ok, n), "; ".join(shield_meas), f"Lá chắn an toàn đạt crash <= 3% và score >= 0.80 trên tập held-out của {n} bộ", err_shield)
    eval_open_challenge(mods, pack_zip, datasets, results)


def git_commit(path: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and len(r.stdout.strip()) == 40 else "0" * 40


def frozen_violations(submission: Path) -> list[str]:
    frozen = LAB / "FROZEN.sha256"
    if not frozen.is_file():
        return []
    bad = []
    for line in frozen.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, rel = line.split(maxsplit=1)
            p = submission / rel.strip()
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                bad.append(f"tệp frozen bị sửa hoặc thiếu: {rel.strip()}")
    return bad


def public_datasets() -> list[tuple[str, Path, dict]]:
    out = []
    for name, bn in (("P1", "perception"), ("P2", "planner")):
        p = LAB / "tests" / "fixtures" / name
        if (p / "meta.json").is_file():
            out.append((name, p, {"primary_bottleneck": bn, "winning_candidate": "v2_staged_patch"}))
    return out


def evaluate(submission: Path, datasets: list[tuple[str, Path, dict]], seed_offset: int = 0, given: dict | None = None, pack_zip: Path | None = None) -> list[dict]:
    mods = load_starter(submission / "starter")
    raw: dict[str, tuple[float, str, str, str | None]] = {}
    eval_unit_criteria(mods, seed_offset, raw, given=given)
    eval_datasets(mods, datasets, raw, given=given, pack_zip=pack_zip)

    checks = []
    for cid, row, max_pts in CRITERIA:
        frac, measured, expected, err = raw.get(cid, (0.0, "chưa chạy", "", "thiếu tiêu chí"))
        pts = round(max_pts * float(frac), 2)
        if isinstance(err, _ExecutionError):
            status = "error"
            reason = str(err)
        elif pts >= max_pts - 1e-6:
            status = "pass"
            reason = "Đạt yêu cầu"
        else:
            status = "fail"
            reason = str(err) if err else "Kết quả chưa khớp kỳ vọng"
        checks.append({
            "id": cid,
            "rubric_row": row,
            "status": status,
            "points": pts,
            "max_points": max_pts,
            "measured": measured,
            "expected": expected,
            "reason": reason,
            "evidence": f"starter/{MODULES[0]}.py",
        })
    return checks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Chấm công khai lab t4d28")
    ap.add_argument("--submission", default=".")
    ap.add_argument("--out", default="results/score_public.json")
    ap.add_argument("--profile", choices=["core", "full"], default="core")
    ap.add_argument("--pack", default=None, help="Đường dẫn tới gói chấm ẩn .zip phát hành cuối buổi trên GitHub Releases")
    args = ap.parse_args(argv)

    sub = Path(args.submission).resolve()
    if not (sub / "starter").is_dir():
        print(f"Không tìm thấy thư mục starter/ trong {sub}", file=sys.stderr)
        return 2

    pack_zip = Path(args.pack).resolve() if args.pack else None
    if pack_zip is not None and not pack_zip.is_file():
        print(f"Không tìm thấy tệp gói chấm ẩn: {pack_zip}", file=sys.stderr)
        return 2

    t0 = time.monotonic()
    checks = evaluate(sub, public_datasets(), seed_offset=0, given=None, pack_zip=pack_zip)
    violations = frozen_violations(sub) if sub == LAB else []
    d_points = round(sum(c["points"] for c in checks), 2)
    payload = {
        "lab": LAB_ID,
        "version": VERSION,
        "commit": git_commit(sub),
        "mode": "public",
        "profile": args.profile,
        "llm_mode": "none",
        "checks": checks,
        "rule_violations": violations,
        "d_points": d_points,
        "d_max": D_MAX,
        "seconds": round(time.monotonic() - t0, 2),
    }
    out_path = Path(args.out) if Path(args.out).is_absolute() else (sub / args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for c in checks:
        mark = "ĐẠT " if c["status"] == "pass" else ("LỖI " if c["status"] == "error" else "TRƯỢT")
        print(f"{mark} {c['id']:28s} {c['points']:4.1f}/{c['max_points']:4.1f}  {c['measured']}"
              + (f"  → {c['reason']}" if c["status"] != "pass" else ""))
    if violations:
        for v in violations:
            print(f"VI PHẠM: {v}")
    print(f"\nĐiểm máy chấm thử (public): {d_points}/{D_MAX}")
    has_exec_err = any(c["status"] == "error" for c in checks)
    return 1 if has_exec_err else 0


if __name__ == "__main__":
    sys.exit(main())
