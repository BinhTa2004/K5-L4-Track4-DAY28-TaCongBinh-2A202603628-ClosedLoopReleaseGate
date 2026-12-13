"""Test công khai cho CP2: bẫy vòng hở so với vòng kín, đảo ngược thứ hạng và sửa lỗi B2."""
from __future__ import annotations

import numpy as np
import pytest

from lib import sim
from starter import open_vs_closed


def test_b2_closed_loop_score_collision_is_zero():
    # Slide 36 & 38: va chạm nhân hệ số 0; hoàn thành 90% vượt vạch 1 lần -> 0.90 * 0.7 = 0.63
    assert open_vs_closed.closed_loop_score({"progress": 0.95, "collided": True}) == 0.0
    assert open_vs_closed.closed_loop_score({
        "progress": 0.90,
        "collided": False,
        "stop_line_violations": 1,
        "near_misses": 0,
        "hard_brakes": 0,
    }) == pytest.approx(0.63)


def test_open_loop_ade():
    p = np.array([[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]])
    g = np.array([[1.3, 2.3, 3.3], [1.0, 2.0, 3.6]])
    assert open_vs_closed.open_loop_ade(p, g) == pytest.approx((0.3 * 3 + 0.6) / 6.0)


def test_rank_reversal_on_p1(p1_pack):
    S = p1_pack.scenarios
    sc_list = [
        {"v_init": S["v_init"][i], "t_cut": S["t_cut"][i], "gap_cut": S["gap_cut"][i],
         "v_lead": S["v_lead"][i], "gap_rear": S["gap_rear"][i]}
        for i in range(len(S["v_init"]))
    ]
    ol_l2, cl_sc = {}, {}
    for pl in sim.PLANNER_NAMES:
        preds = np.array([
            sim.predict_openloop_window(pl, p1_pack.openloop["v_histories"][i], p1_pack.openloop["obs_gaps"][i], p1_pack.openloop["obs_v_leads"][i])
            for i in range(len(p1_pack.openloop["v_histories"]))
        ])
        ol_l2[pl] = open_vs_closed.open_loop_ade(preds, p1_pack.openloop["gt_future_x"])
        eps = [sim.run_episode(pl, sc, follower_mode="reactive") for sc in sc_list]
        cl_sc[pl] = float(np.mean([open_vs_closed.closed_loop_score(e) for e in eps]))

    rev = open_vs_closed.rank_reversal_summary(ol_l2, cl_sc)
    assert rev["open_loop_winner"] == "EgoMLP"
    assert rev["closed_loop_winner"] in ("PercMLP_plus", "SafeRule")
    assert rev["winner_reversed"] is True
