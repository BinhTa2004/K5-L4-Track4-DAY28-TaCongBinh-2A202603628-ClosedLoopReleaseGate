"""CLI duy nhất của lab t4d28 (Buổi 13: Đánh giá vòng kín và Cổng phát hành).

    python run.py preflight [--json]     kiểm tra Python, các gói, MSHV, dữ liệu
    python run.py gen-data [--mshv X]    sinh gói dữ liệu riêng vào data/my_data/
    python run.py check CP<n>            chạy test của một checkpoint (CP0–CP6)
    python run.py test                   chạy toàn bộ test công khai
    python run.py all                    chạy CP1–CP5 trên dữ liệu riêng, ghi results/
    python run.py hint CP<n>             in gợi ý của checkpoint (GUIDE.md)
    python run.py init-report            chép mẫu báo cáo sang submission/
    python run.py submit-check           kiểm tra hồ sơ trước khi nộp
    python run.py clean                  xoá tệp tạm (không xoá results/, submission/)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

LAB = Path(__file__).resolve().parent
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

RES = LAB / "results"
SUB = LAB / "submission"
MY_DATA = LAB / "data" / "my_data"
CP_TESTS = {
    "CP1": ["tests/test_cp1_replay.py"],
    "CP2": ["tests/test_cp2_open_vs_closed.py"],
    "CP3": ["tests/test_cp3_scenarios.py"],
    "CP4": ["tests/test_cp4_diagnosis.py"],
    "CP5": ["tests/test_cp5_release_gate.py"],
}
PIPELINE_CPS = tuple(CP_TESTS)
EVIDENCE_FILES = (
    "cp1_replay.json",
    "cp2_open_vs_closed.json",
    "cp3_scenarios.json",
    "cp4_diagnosis.json",
    "cp5_release_gate.json",
    "release_sheet.json",
    "fig_cp2_open_vs_closed.png",
    "fig_cp3_cutin_grid.png",
    "fig_cp4_oracle_latency.png",
    "fig_cp5_release_gate.png",
)
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)")


def read_mshv() -> str:
    p = LAB / "MSHV.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def valid_mshv(m: str) -> bool:
    return 4 <= len(m) <= 20 and m.isalnum()


def cmd_preflight(args) -> int:
    checks = []

    def add(name, ok, hint=""):
        checks.append({"check": name, "ok": bool(ok), "hint": "" if ok else hint})

    add("python", (3, 11) <= sys.version_info[:2] < (3, 14), "Cần Python 3.11–3.13 (khuyến nghị 3.12)")
    pins = dict(re.findall(r'"([A-Za-z0-9_-]+)==([^"]+)"', (LAB / "pyproject.toml").read_text(encoding="utf-8")))
    for pkg in ("numpy", "matplotlib", "pytest"):
        try:
            mod = __import__(pkg)
            add(f"{pkg}=={pins[pkg]}", mod.__version__ == pins[pkg], f"đang có {mod.__version__}: chạy make setup")
        except ImportError:
            add(f"{pkg}=={pins[pkg]}", False, "chưa cài: chạy make setup")
    m = read_mshv()
    add("MSHV.txt", valid_mshv(m), "ghi mã số học viên (4–20 ký tự chữ/số) vào MSHV.txt")
    if (MY_DATA / "meta.json").exists():
        from lib.io import check_hashes
        meta = json.loads((MY_DATA / "meta.json").read_text(encoding="utf-8"))
        add("data/my_data hash", not check_hashes(MY_DATA), "dữ liệu đã đổi: chạy lại python run.py gen-data")
        add("data/my_data khớp MSHV", meta.get("mshv") == m, "dữ liệu sinh từ MSHV khác: chạy lại python run.py gen-data")
    else:
        add("data/my_data", False, "chưa có dữ liệu: chạy python run.py gen-data")
    try:
        RES.mkdir(exist_ok=True)
        (RES / ".write_test").write_text("x", encoding="utf-8")
        (RES / ".write_test").unlink()
        add("ghi results/", True)
    except OSError:
        add("ghi results/", False, "không ghi được results/")

    ok = all(c["ok"] for c in checks)
    (RES / "preflight.json").write_text(json.dumps({"ok": ok, "checks": checks}, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        for c in checks:
            print(f"{'ĐẠT     ' if c['ok'] else 'CHƯA ĐẠT'} {c['check']}" + (f"  → {c['hint']}" if c["hint"] else ""))
    return 0 if ok else 1


def cmd_gen_data(args) -> int:
    mshv = args.mshv or read_mshv()
    if not valid_mshv(mshv):
        print("MSHV trống hoặc không hợp lệ: ghi vào MSHV.txt hoặc dùng --mshv", file=sys.stderr)
        return 2
    if args.mshv and args.mshv != read_mshv():
        (LAB / "MSHV.txt").write_text(args.mshv + "\n", encoding="utf-8")
    sys.path.insert(0, str(LAB / "data"))
    import generate
    if MY_DATA.exists():
        shutil.rmtree(MY_DATA)
    seed = generate.seed_from_mshv(mshv)
    generate.generate(MY_DATA, generate.variant_from_seed(seed), seed, mshv)
    print(f"Đã sinh dữ liệu kiểm thử cho MSHV {mshv} tại data/my_data/")
    return 0


def pytest_run(paths, extra=()) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", *extra, *paths]
    return subprocess.run(cmd, cwd=LAB).returncode


def section(text: str, title: str) -> str:
    m = re.search(rf"^##+ {re.escape(title)}.*?$(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def predictions_complete(text: str) -> bool:
    rows = re.findall(r"^\s*\|\s*([1-5])\s*\|[^|\n]*\|([^\n]*)$", section(text, "1. Dự đoán"), re.M)
    return (sorted(i for i, _ in rows) == list("12345")
            and all(answer.strip().rstrip("|").strip() and "_(điền)_" not in answer for _, answer in rows))


def cmd_check(args) -> int:
    cp = args.cp.upper()
    if cp == "CP0":
        rc = cmd_preflight(argparse.Namespace(json=False))
        rep = SUB / "REPORT.md"
        pred = rep.is_file() and predictions_complete(rep.read_text(encoding="utf-8"))
        print(f"{'ĐẠT     ' if pred else 'CHƯA ĐẠT'} mục Dự đoán trong submission/REPORT.md"
              + ("" if pred else "  → chạy python run.py init-report rồi điền 5 dự đoán"))
        return 0 if rc == 0 and pred else 1
    if cp == "CP6":
        return cmd_submit_check(args)
    if cp not in CP_TESTS:
        print(f"Không có checkpoint {args.cp}. Dùng CP0–CP6.", file=sys.stderr)
        return 2
    rc = pytest_run(CP_TESTS[cp])
    print(f"\n{cp}: {'ĐẠT' if rc == 0 else 'CHƯA ĐẠT'}" + ("" if rc == 0 else f"  → python run.py hint {cp}"))
    return 0 if rc == 0 else 1


def cmd_test(args) -> int:
    return pytest_run(["tests"])


def cmd_hint(args) -> int:
    text = (LAB / "GUIDE.md").read_text(encoding="utf-8")
    s = section(text, args.cp.upper())
    if not s:
        print(f"Không có gợi ý cho {args.cp}", file=sys.stderr)
        return 2
    print(s.strip())
    return 0


def step(name, fn, status):
    try:
        fn()
        status[name] = "ok"
        print(f"ĐẠT      {name}")
    except NotImplementedError as exc:
        status[name] = f"todo: {exc}"
        print(f"CHƯA LÀM {name}: {exc}")
    except Exception as exc:
        status[name] = f"error: {type(exc).__name__}: {exc}"
        print(f"LỖI      {name}: {type(exc).__name__}: {exc}")
        traceback.print_exc(limit=3)


def starter_hashes() -> dict[str, str]:
    files = sorted((LAB / "starter").glob("*.py"))
    return {p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}


def evidence_hash(path: Path) -> str:
    payload = path.read_bytes()
    if path.suffix == ".json":
        payload = payload.replace(b"\r\n", b"\n")
        if not isinstance(json.loads(payload), dict):
            raise ValueError("JSON phải chứa một object")
    elif not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("không đọc được chữ ký PNG")
    return hashlib.sha256(payload).hexdigest()


def cmd_all(args) -> int:
    RES.mkdir(exist_ok=True)
    status_path = RES / "run_status.json"
    status = dict.fromkeys(PIPELINE_CPS, "pending")
    summary = {"mshv": read_mshv(), "status": status, "starter_sha256": starter_hashes()}
    status_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    import numpy as np
    from lib import plots, sim
    from lib.io import load_pack, write_json
    from starter import diagnosis, open_vs_closed, release_gate, replay, scenarios

    pack = load_pack(Path(args.data) if args.data else MY_DATA)
    summary["data"] = str(pack.path.relative_to(LAB)) if pack.path.is_relative_to(LAB) else str(pack.path)
    summary["mshv"] = pack.meta.get("mshv")

    S = pack.scenarios
    sc_list = [
        {
            "v_init": float(S["v_init"][i]),
            "t_cut": float(S["t_cut"][i]),
            "gap_cut": float(S["gap_cut"][i]),
            "v_lead": float(S["v_lead"][i]),
            "gap_rear": float(S["gap_rear"][i]),
        }
        for i in range(len(S["v_init"]))
    ]
    state: dict = {}

    def cp1():
        m_ok = replay.validate_manifest(pack.manifests["valid_manifest"])
        m_bad = replay.validate_manifest(pack.manifests["incomplete_manifest"])
        tol_gpu = replay.compare_replay_outputs(pack.replay["ref_scores"], pack.replay["gpu_rerun_scores"], atol=1e-4)
        tol_bug = replay.compare_replay_outputs(pack.replay["ref_scores"], pack.replay["buggy_order_scores"], atol=1e-4)
        drop_v1 = replay.realtime_drop_rate(pack.replay["latencies_v1_ms"], budget_ms=33.3)
        drop_v2 = replay.realtime_drop_rate(pack.replay["latencies_v2_ms"], budget_ms=33.3)
        sdiff = replay.perception_slice_diff(
            pack.manifests["v1_slice_recalls"],
            pack.manifests["v2_slice_recalls"],
            max_regression=0.02,
        )
        state["m_ok"] = m_ok
        state["tol_gpu"] = tol_gpu
        state["drop_v2"] = drop_v2
        state["sdiff"] = sdiff
        write_json(RES / "cp1_replay.json", {
            "valid_manifest_check": m_ok,
            "incomplete_manifest_check": m_bad,
            "gpu_rerun_comparison": tol_gpu,
            "message_order_bug_comparison": tol_bug,
            "v1_mean_latency_ms": float(np.mean(pack.replay["latencies_v1_ms"])),
            "v2_mean_latency_ms": float(np.mean(pack.replay["latencies_v2_ms"])),
            "v1_frame_drop_rate": drop_v1,
            "v2_frame_drop_rate": drop_v2,
            "perception_slice_diff": sdiff,
        })

    def cp2():
        ol_l2 = {}
        cl_scores = {}
        cl_crash_rates = {}
        for pl in sim.PLANNER_NAMES:
            preds = np.array([
                sim.predict_openloop_window(
                    pl,
                    pack.openloop["v_histories"][i],
                    float(pack.openloop["obs_gaps"][i]),
                    float(pack.openloop["obs_v_leads"][i]),
                )
                for i in range(len(pack.openloop["v_histories"]))
            ])
            ol_l2[pl] = open_vs_closed.open_loop_ade(preds, pack.openloop["gt_future_x"])
            eps = [sim.run_episode(pl, sc, follower_mode="reactive") for sc in sc_list]
            cl_scores[pl] = float(np.mean([open_vs_closed.closed_loop_score(e) for e in eps]))
            cl_crash_rates[pl] = float(np.mean([1.0 if e["collided"] else 0.0 for e in eps]))
        rev = open_vs_closed.rank_reversal_summary(ol_l2, cl_scores)
        state["rev"] = rev
        write_json(RES / "cp2_open_vs_closed.json", {
            "open_loop_ade_m": ol_l2,
            "closed_loop_mean_score": cl_scores,
            "closed_loop_crash_rate": cl_crash_rates,
            "ranking_comparison": rev,
        })
        plots.plot_open_vs_closed(ol_l2, cl_scores, RES / "fig_cp2_open_vs_closed.png")

    def cp3():
        rep_eps = [sim.run_episode("SafeRule", sc, follower_mode="replay") for sc in sc_list]
        rea_eps = [sim.run_episode("SafeRule", sc, follower_mode="reactive") for sc in sc_list]
        agent_cmp = scenarios.compare_agent_modes(rep_eps, rea_eps)
        ttcs_safe = [scenarios.min_ttc(e["gaps_m"], e["ego_speeds"], e["lead_speeds"]) for e in rea_eps]
        cov = scenarios.scenario_grid_coverage(S["logged_event_params"], S["gap_bins"], S["speed_bins"])

        grid_gaps = np.array([1.4, 1.8, 2.2, 2.6, 3.0, 3.4])
        grid_delays_ms = np.array([0.0, 75.0, 150.0, 225.0, 300.0])
        fb_perc = scenarios.find_failure_boundary("PercMLP", grid_gaps, grid_delays_ms, sim.run_episode)
        fb_plus = scenarios.find_failure_boundary("PercMLP_plus", grid_gaps, grid_delays_ms, sim.run_episode)
        mat_perc = fb_perc["crash_matrix"]
        mat_plus = fb_plus["crash_matrix"]

        state["grid_crash_perc"] = float(fb_perc["crash_rate"])
        state["grid_crash_plus"] = float(fb_plus["crash_rate"])
        write_json(RES / "cp3_scenarios.json", {
            "agent_mode_comparison": agent_cmp,
            "safe_rule_p10_min_ttc_s": float(np.percentile(ttcs_safe, 10)),
            "operating_domain_coverage": cov,
            "failure_boundary": {
                "delays_ms": grid_delays_ms.tolist(),
                "PercMLP_critical_gaps_m": fb_perc["critical_gaps"],
                "PercMLP_plus_critical_gaps_m": fb_plus["critical_gaps"],
            },
            "cutin_grid_crash_rate": {
                "PercMLP": state["grid_crash_perc"],
                "PercMLP_plus": state["grid_crash_plus"],
            },
        })
        plots.plot_cutin_grids(grid_gaps, grid_delays_ms, mat_perc, mat_plus, RES / "fig_cp3_cutin_grid.png")

    def cp4():
        v1_pass = np.array([
            sim.run_episode("SafeRule", sc_list[i], det_detect_delay_s=float(S["v1_delay"][i]), det_missed=bool(S["v1_missed"][i]))["success"]
            for i in range(len(sc_list))
        ], dtype=bool)
        v2_mono_pass = np.array([
            sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=bool(S["v2_missed"][i]))["success"]
            for i in range(len(sc_list))
        ], dtype=bool)
        v2_patched_pass = np.array([
            sim.run_episode("PercMLP_plus", sc_list[i], det_detect_delay_s=float(S["v2_patched_delay"][i]), det_missed=bool(S["v2_patched_missed"][i]))["success"]
            for i in range(len(sc_list))
        ], dtype=bool)

        w_v1 = diagnosis.wilson_interval(int(np.sum(v1_pass)), len(v1_pass))
        w_v2_mono = diagnosis.wilson_interval(int(np.sum(v2_mono_pass)), len(v2_mono_pass))
        w_v2_patched = diagnosis.wilson_interval(int(np.sum(v2_patched_pass)), len(v2_patched_pass))
        boot_v2_patched = diagnosis.scene_cluster_bootstrap_ci(v2_patched_pass, S["cluster_id"], n_boot=400, seed=13)
        paired = diagnosis.paired_rollout_diff(v1_pass, v2_patched_pass)
        zero_crash_30_bound = diagnosis.rule_of_three_upper_bound(30, alpha=0.05)

        base_rate = float(np.mean(v2_mono_pass))
        orc_perc = float(np.mean([
            sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=False)["success"]
            for i in range(len(sc_list))
        ]))
        orc_plan = float(np.mean([
            sim.run_episode("SafeRule", sc_list[i], det_detect_delay_s=float(S["v2_delay"][i]), det_missed=bool(S["v2_missed"][i]))["success"]
            for i in range(len(sc_list))
        ]))
        orc_delay = float(np.mean([
            sim.run_episode("PercMLP", sc_list[i], det_detect_delay_s=0.0, det_missed=bool(S["v2_missed"][i]))["success"]
            for i in range(len(sc_list))
        ]))
        oracle_attr = diagnosis.oracle_bottleneck_attribution(
            base_rate,
            {"perception": orc_perc, "planner": orc_plan, "delay": orc_delay},
        )
        state["oracle_attr"] = oracle_attr
        write_json(RES / "cp4_diagnosis.json", {
            "v1_success_rate": float(np.mean(v1_pass)),
            "v1_wilson_95": list(w_v1),
            "v2_monolith_success_rate": base_rate,
            "v2_monolith_wilson_95": list(w_v2_mono),
            "v2_patched_success_rate": float(np.mean(v2_patched_pass)),
            "v2_patched_wilson_95": list(w_v2_patched),
            "v2_patched_cluster_bootstrap_95": list(boot_v2_patched),
            "paired_v1_vs_v2_patched": paired,
            "zero_crash_30_runs_pmax_95": zero_crash_30_bound,
            "oracle_substitution": oracle_attr,
        })

    def cp5():
        thresholds = pack.candidates["gate_thresholds"]
        m_ok = state.get("m_ok") or replay.validate_manifest(pack.manifests["valid_manifest"])
        tol_gpu = state.get("tol_gpu") or replay.compare_replay_outputs(
            pack.replay["ref_scores"], pack.replay["gpu_rerun_scores"], atol=1e-4
        )
        drop_v2 = state["drop_v2"] if "drop_v2" in state else replay.realtime_drop_rate(pack.replay["latencies_v2_ms"])
        sdiff = state.get("sdiff") or replay.perception_slice_diff(
            pack.manifests["v1_slice_recalls"], pack.manifests["v2_slice_recalls"]
        )

        grid_gaps = np.array([1.4, 1.8, 2.2, 2.6, 3.0, 3.4])
        grid_delays_ms = np.array([0.0, 75.0, 150.0, 225.0, 300.0])

        def _grid_crash(pl_name: str) -> float:
            vals = [
                1.0 if sim.run_episode(pl_name, {"v_init": 1.85, "t_cut": 2.0, "gap_cut": float(gp), "v_lead": 0.05}, extra_delay_s=dl / 1000.0)["collided"] else 0.0
                for dl in grid_delays_ms for gp in grid_gaps
            ]
            return float(np.mean(vals))

        cand_reports = {}
        gate_summary = {}
        for cname, cfg in pack.candidates["candidates"].items():
            pl = cfg["planner"]
            dmode = cfg["det_mode"]
            delays_arr = S["v2_patched_delay"] if dmode == "v2_patched" else S["v2_delay"]
            missed_arr = S["v2_patched_missed"] if dmode == "v2_patched" else S["v2_missed"]

            passes = [
                sim.run_episode(pl, sc_list[i], det_detect_delay_s=float(delays_arr[i]), det_missed=bool(missed_arr[i]))["success"]
                for i in range(len(sc_list))
            ]
            w_lo, _ = diagnosis.wilson_interval(int(sum(passes)), len(passes))
            stress_200 = float(np.mean([
                sim.run_episode(pl, sc_list[i], extra_delay_s=0.20, det_detect_delay_s=float(delays_arr[i]), det_missed=bool(missed_arr[i]))["success"]
                for i in range(len(sc_list))
            ]))
            f_drop = cfg["frame_drop_rate_override"] if cfg["frame_drop_rate_override"] is not None else drop_v2
            min_sd = cfg["min_slice_delta_override"] if cfg["min_slice_delta_override"] is not None else sdiff["min_delta"]
            g_crash = _grid_crash(pl)

            ev = {
                "manifest_valid": m_ok["valid"],
                "replay_within_tol": tol_gpu["within_tol"],
                "frame_drop_rate": f_drop,
                "min_slice_delta": min_sd,
                "closed_loop_wilson_low": w_lo,
                "reactive_grid_crash_rate": g_crash,
                "stress_200ms_success": stress_200,
            }
            gate_res = release_gate.evaluate_release_gate(ev, thresholds)
            cand_reports[cname] = {
                "evidence": ev,
                "gate": gate_res,
                "closed_loop_wilson_low": w_lo,
            }
            gate_summary[cname] = gate_res

        plan = release_gate.choose_release_plan(cand_reports)
        # Tinh chỉnh lá chắn an toàn bọc quanh PercMLP trên 24 kịch bản đầu (tuning), chấm trên 36 kịch bản sau (eval)
        shield_cfg = release_gate.tune_safety_shield(sc_list[:24], sim.run_episode)
        shield_eval_eps = [
            sim.run_episode("PercMLP", sc, follower_mode="reactive",
                            shield_ttc_s=shield_cfg["shield_ttc_s"], shield_brake=shield_cfg["shield_brake"])
            for sc in sc_list[24:]
        ]
        shield_eval_crash = float(np.mean([1.0 if e["collided"] else 0.0 for e in shield_eval_eps]))
        shield_eval_score = float(np.mean([open_vs_closed.closed_loop_score(e) for e in shield_eval_eps]))

        # Đường suy giảm theo độ trễ 0 / 100 / 200 ms để vẽ cùng Oracle Substitution
        delays_ms = [0, 100, 200]
        v1_curve, v2_unp_curve, v2_pat_curve = [], [], []
        for d_ms in delays_ms:
            ed = d_ms / 1000.0
            v1_curve.append(float(np.mean([
                sim.run_episode("SafeRule", sc_list[i], extra_delay_s=ed, det_detect_delay_s=float(S["v1_delay"][i]), det_missed=bool(S["v1_missed"][i]))["success"]
                for i in range(len(sc_list))
            ])))
            v2_unp_curve.append(float(np.mean([
                sim.run_episode("PercMLP_plus", sc_list[i], extra_delay_s=ed, det_detect_delay_s=float(S["v2_delay"][i]), det_missed=bool(S["v2_missed"][i]))["success"]
                for i in range(len(sc_list))
            ])))
            v2_pat_curve.append(float(np.mean([
                sim.run_episode("PercMLP_plus", sc_list[i], extra_delay_s=ed, det_detect_delay_s=float(S["v2_patched_delay"][i]), det_missed=bool(S["v2_patched_missed"][i]))["success"]
                for i in range(len(sc_list))
            ])))
        stress_curve = {
            "delays_ms": delays_ms,
            "v1_success": v1_curve,
            "v2_unpatched_det": v2_unp_curve,
            "v2_patched": v2_pat_curve,
            "v2_unpatched_drop_0_to_200ms": release_gate.stress_degradation_drop(v2_unp_curve[0], v2_unp_curve[-1]),
        }
        orc_info = state.get("oracle_attr") or {"top_bottleneck": "unknown", "gains": {"planner": 0.0, "perception": 0.0, "delay": 0.0}}
        plots.plot_oracle_and_latency(orc_info, stress_curve, RES / "fig_cp4_oracle_latency.png")
        plots.plot_release_gate_matrix(gate_summary, RES / "fig_cp5_release_gate.png")

        write_json(RES / "cp5_release_gate.json", {
            "thresholds": thresholds,
            "candidates": cand_reports,
            "latency_stress_curve": stress_curve,
            "safety_shield_tuning": shield_cfg,
            "safety_shield_heldout_eval": {
                "collision_rate": shield_eval_crash,
                "mean_closed_loop_score": shield_eval_score,
            },
            "release_plan": plan,
        })
        write_json(RES / "release_sheet.json", {
            "mshv": pack.meta.get("mshv"),
            "stage_1_replay": {"regressed_slices": sdiff["regressed_slices"], "v2_frame_drop_rate": drop_v2},
            "stage_2_open_vs_closed": state.get("rev", {}),
            "stage_4_5_scenarios_reactive": {
                "PercMLP_grid_crash": state.get("grid_crash_perc"),
                "PercMLP_plus_grid_crash": state.get("grid_crash_plus"),
            },
            "stage_7_bottleneck": orc_info.get("top_bottleneck"),
            "final_release_decision": plan,
        })

    for name, fn in (("CP1", cp1), ("CP2", cp2), ("CP3", cp3), ("CP4", cp4), ("CP5", cp5)):
        step(name, fn, status)

    complete = all(v == "ok" for v in status.values())
    if complete:
        digests = {}
        for name in EVIDENCE_FILES:
            try:
                digests[name] = evidence_hash(RES / name)
            except (OSError, ValueError) as exc:
                complete = False
                print(f"LỖI      results/{name}: {exc}")
        if complete:
            summary["evidence_sha256"] = digests
    write_json(status_path, summary)
    return 0 if complete else 1


def cmd_init_report(args) -> int:
    SUB.mkdir(exist_ok=True)
    for src, dst in (("REPORT_TEMPLATE.md", "REPORT.md"), ("REFLECTION_TEMPLATE.md", "REFLECTION.md")):
        d = SUB / dst
        if d.exists() and not args.force:
            print(f"Đã có submission/{dst} (giữ nguyên; dùng --force để ghi đè)")
            continue
        shutil.copyfile(LAB / src, d)
        print(f"Đã tạo submission/{dst}")
    return 0


def frozen_bad() -> list[str]:
    bad = []
    for line in (LAB / "FROZEN.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, rel = line.split(maxsplit=1)
            p = LAB / rel.strip()
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                bad.append(rel.strip())
    return bad


def cmd_submit_check(args) -> int:
    problems = []
    if not valid_mshv(read_mshv()):
        problems.append("MSHV.txt trống hoặc sai định dạng")
    problems += [f"tệp frozen bị sửa: {p}" for p in frozen_bad()]
    problems += [f"thiếu results/{name}: chạy python run.py all"
                 for name in (*EVIDENCE_FILES, "run_status.json") if not (RES / name).is_file()]
    status_path = RES / "run_status.json"
    if status_path.is_file():
        try:
            st = json.loads(status_path.read_text(encoding="utf-8"))
            statuses = st["status"]
            if not isinstance(statuses, dict):
                raise ValueError("status phải là object")
        except (OSError, ValueError, KeyError, TypeError):
            problems.append("không đọc được results/run_status.json: chạy lại python run.py all")
        else:
            if st.get("mshv") != read_mshv():
                problems.append("results/ được sinh từ dữ liệu của MSHV khác: chạy lại gen-data và all")
            incomplete = [cp for cp in PIPELINE_CPS if statuses.get(cp) != "ok"]
            if incomplete:
                problems.append(f"lượt chạy gần nhất chưa hoàn tất {', '.join(incomplete)}: chạy lại python run.py all")
            if st.get("starter_sha256") != starter_hashes():
                problems.append("mã starter/ đã đổi sau lần chạy all: chạy lại python run.py all")
            if not incomplete:
                expected = st.get("evidence_sha256")
                if not isinstance(expected, dict):
                    problems.append("thiếu dấu vân tay kết quả: chạy lại python run.py all")
                else:
                    for name in EVIDENCE_FILES:
                        path = RES / name
                        if not path.is_file():
                            continue
                        try:
                            digest = evidence_hash(path)
                        except (OSError, ValueError) as exc:
                            problems.append(f"results/{name} bị hỏng ({exc}): chạy lại python run.py all")
                        else:
                            if digest != expected.get(name):
                                problems.append(f"results/{name} đã đổi sau lượt chạy: chạy lại python run.py all")
    for f in ("REPORT.md", "REFLECTION.md"):
        p = SUB / f
        if not p.is_file():
            problems.append(f"thiếu submission/{f}: chạy python run.py init-report")
            continue
        try:
            body = p.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            problems.append(f"không đọc được submission/{f}: lưu tệp ở định dạng UTF-8")
            continue
        if not body.strip():
            problems.append(f"submission/{f} còn trống")
        else:
            n = body.count("_(điền)_")
            if n:
                problems.append(f"submission/{f} còn {n} ô _(điền)_")
    for p in list(SUB.rglob("*")) + list(RES.glob("*.json")) + [LAB / "MSHV.txt"]:
        if p.is_file() and p.suffix in (".md", ".json", ".txt") and SECRET.search(
            p.read_text(encoding="utf-8", errors="ignore")
        ):
            problems.append(f"có chuỗi giống khoá bí mật (API key, token) trong {p.relative_to(LAB)}")
    for p in problems:
        print(f"CHƯA ĐẠT {p}")
    if problems:
        return 1
    print("SẴN SÀNG NỘP (lệnh này chỉ kiểm tra hồ sơ, không chấm điểm)")
    return 0


def cmd_clean(args) -> int:
    for d in (".work", "runs", ".cache", ".pytest_cache"):
        shutil.rmtree(LAB / d, ignore_errors=True)
    for p in LAB.rglob("__pycache__"):
        if ".venv" not in p.parts:
            shutil.rmtree(p, ignore_errors=True)
    print("Đã xoá tệp tạm (giữ results/, submission/, data/my_data/)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="run.py", description="Lab t4d28: đánh giá vòng kín và cổng phát hành")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preflight")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("gen-data")
    p.add_argument("--mshv")
    p = sub.add_parser("check")
    p.add_argument("cp")
    sub.add_parser("test")
    p = sub.add_parser("all")
    p.add_argument("--data", help="thư mục dữ liệu khác data/my_data (ví dụ tests/fixtures/P1)")
    p = sub.add_parser("hint")
    p.add_argument("cp")
    p = sub.add_parser("init-report")
    p.add_argument("--force", action="store_true")
    sub.add_parser("submit-check")
    sub.add_parser("clean")
    args = ap.parse_args(argv)
    fn = {
        "preflight": cmd_preflight,
        "gen-data": cmd_gen_data,
        "check": cmd_check,
        "test": cmd_test,
        "all": cmd_all,
        "hint": cmd_hint,
        "init-report": cmd_init_report,
        "submit-check": cmd_submit_check,
        "clean": cmd_clean,
    }[args.cmd]
    return fn(args)


if __name__ == "__main__":
    sys.exit(main())
