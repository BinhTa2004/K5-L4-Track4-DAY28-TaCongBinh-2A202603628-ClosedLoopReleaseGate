"""Test công khai cho CP3: TTC, độ bao phủ ô miền vận hành và tác nhân phản ứng."""
from __future__ import annotations

import math
import numpy as np
import pytest

from lib import sim
from starter import scenarios


def test_min_ttc_cases():
    # Người đứng yên cách 3.0 m, robot đi 1.5 m/s -> TTC = 2.0 s (Slide 60)
    assert scenarios.min_ttc(np.array([4.5, 3.0]), np.array([1.5, 1.5]), np.array([0.0, 0.0])) == pytest.approx(2.0)
    # Không tiến lại gần -> inf
    assert math.isinf(scenarios.min_ttc(np.array([3.0, 4.0]), np.array([1.0, 1.0]), np.array([1.5, 1.5])))
    # Đã chạm (gap <= 0) -> 0.0
    assert scenarios.min_ttc(np.array([1.0, 0.0]), np.array([1.5, 1.5]), np.array([0.0, 0.0])) == 0.0


def test_scenario_grid_coverage(p1_pack):
    S = p1_pack.scenarios
    cov = scenarios.scenario_grid_coverage(S["logged_event_params"], S["gap_bins"], S["speed_bins"])
    assert cov["total_cells"] == 20
    assert cov["covered_cells"] + cov["empty_cells"] == 20
    assert 0.20 <= cov["coverage_ratio"] <= 0.65


def test_reactive_vs_replay_agents(p1_pack):
    S = p1_pack.scenarios
    sc_list = [
        {"v_init": S["v_init"][i], "t_cut": S["t_cut"][i], "gap_cut": S["gap_cut"][i],
         "v_lead": S["v_lead"][i], "gap_rear": S["gap_rear"][i]}
        for i in range(len(S["v_init"]))
    ]
    rep = [sim.run_episode("SafeRule", sc, follower_mode="replay") for sc in sc_list]
    rea = [sim.run_episode("SafeRule", sc, follower_mode="reactive") for sc in sc_list]
    cmp_res = scenarios.compare_agent_modes(rep, rea)
    assert cmp_res["false_rear_collisions_removed"] >= 20
    assert cmp_res["reactive_rear_collisions"] == 0


def test_find_failure_boundary_monotonic():
    def _toy(pl, sc, extra_delay_s=0.0):
        return {"collided": sc["gap_cut"] < 2.0 + 4.0 * extra_delay_s}

    res = scenarios.find_failure_boundary("toy", np.array([1.5, 2.0, 2.5, 3.0]), np.array([0.0, 100.0, 300.0]), _toy)
    assert res["crash_matrix"].shape == (3, 4)
    assert res["critical_gaps"][0] == pytest.approx(2.0)
    assert res["critical_gaps"][1] == pytest.approx(2.5)
    assert math.isinf(res["critical_gaps"][2])
