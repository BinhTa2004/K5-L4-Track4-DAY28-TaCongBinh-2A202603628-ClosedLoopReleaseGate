"""Test công khai cho CP5: cổng phát hành 6 quy tắc và chọn kế hoạch phát hành."""
from __future__ import annotations

import pytest

from lib import sim
from starter import release_gate

TH = {
    "max_frame_drop_rate": 0.02,
    "max_slice_regression": 0.02,
    "min_wilson_low": 0.80,
    "max_grid_crash_rate": 0.12,
    "min_stress_200ms_success": 0.72,
    "rollback_slice_delta": -0.12,
    "rollback_crash_rate": 0.40,
}


def test_b4_stress_degradation_drop_sign():
    assert release_gate.stress_degradation_drop(0.90, 0.58) == pytest.approx(0.32)
    assert release_gate.stress_degradation_drop(0.80, 0.85) == pytest.approx(-0.05)


def test_tune_safety_shield_rescues_perc_mlp_on_heldout(p2_pack):
    S = p2_pack.scenarios
    sc_list = [
        {"v_init": float(S["v_init"][i]), "t_cut": float(S["t_cut"][i]), "gap_cut": float(S["gap_cut"][i]),
         "v_lead": float(S["v_lead"][i]), "gap_rear": float(S["gap_rear"][i])}
        for i in range(len(S["v_init"]))
    ]
    sh = release_gate.tune_safety_shield(sc_list[:24], sim.run_episode)
    eval_eps = [
        sim.run_episode("PercMLP", sc, follower_mode="reactive",
                        shield_ttc_s=sh["shield_ttc_s"], shield_brake=sh["shield_brake"])
        for sc in sc_list[24:]
    ]
    crash_rate = sum(1 for e in eval_eps if e["collided"]) / len(eval_eps)
    assert crash_rate <= 0.03


def test_evaluate_release_gate_three_outcomes():
    ev_pass = {
        "manifest_valid": True,
        "replay_within_tol": True,
        "frame_drop_rate": 0.005,
        "min_slice_delta": -0.005,
        "closed_loop_wilson_low": 0.90,
        "reactive_grid_crash_rate": 0.02,
        "stress_200ms_success": 0.92,
    }
    r_pass = release_gate.evaluate_release_gate(ev_pass, TH)
    assert r_pass["decision"] == "PROMOTE" and r_pass["passed_all"] is True

    ev_hold = {**ev_pass, "frame_drop_rate": 0.15, "min_slice_delta": -0.07}
    r_hold = release_gate.evaluate_release_gate(ev_hold, TH)
    assert r_hold["decision"] == "HOLD"
    assert set(r_hold["failed_rules"]) == {"R2_realtime_latency", "R3_slice_non_regression"}

    ev_rb = {**ev_pass, "reactive_grid_crash_rate": 0.75}
    r_rb = release_gate.evaluate_release_gate(ev_rb, TH)
    assert r_rb["decision"] == "ROLLBACK"


def test_choose_release_plan_promote_and_fallback():
    cands = {
        "v2_monolith": {"gate": {"decision": "ROLLBACK"}, "closed_loop_wilson_low": 0.20},
        "v2_dagger_only": {"gate": {"decision": "HOLD"}, "closed_loop_wilson_low": 0.88},
        "v2_staged_patch": {"gate": {"decision": "PROMOTE"}, "closed_loop_wilson_low": 0.91},
    }
    plan = release_gate.choose_release_plan(cands)
    assert plan["selected_candidate"] == "v2_staged_patch"
    assert plan["action"] == "PROMOTE"

    all_blocked = {
        "v2_monolith": {"gate": {"decision": "ROLLBACK"}, "closed_loop_wilson_low": 0.20},
        "v2_dagger_only": {"gate": {"decision": "HOLD"}, "closed_loop_wilson_low": 0.88},
    }
    fallback = release_gate.choose_release_plan(all_blocked)
    assert fallback["selected_candidate"] == "keep_v1"
    assert fallback["action"] == "HOLD_ALL"
