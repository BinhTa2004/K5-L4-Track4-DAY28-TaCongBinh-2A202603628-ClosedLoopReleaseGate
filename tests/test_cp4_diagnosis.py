"""Test công khai cho CP4: khoảng tin cậy Wilson, quy tắc 3/N (B3), chạy cặp và Oracle Substitution."""
from __future__ import annotations

import numpy as np
import pytest

from starter import diagnosis


def test_b3_rule_of_three_upper_bound():
    # Slide 47–48: 30 lượt đêm mưa 0 va chạm -> cận trên 95% ≈ 9,5% (chứ không phải 0%!)
    p30 = diagnosis.rule_of_three_upper_bound(30, alpha=0.05)
    assert p30 == pytest.approx(1.0 - 0.05 ** (1.0 / 30.0), abs=1e-4)
    with pytest.raises(ValueError):
        diagnosis.rule_of_three_upper_bound(0)


def test_wilson_interval_slide46():
    lo, hi = diagnosis.wilson_interval(50, 50, z=1.96)
    assert lo == pytest.approx(0.9289, abs=2e-3) and hi == pytest.approx(1.0, abs=1e-6)
    lo2, hi2 = diagnosis.wilson_interval(41, 50, z=1.96)
    assert lo2 == pytest.approx(0.692, abs=3e-3) and hi2 == pytest.approx(0.902, abs=3e-3)


def test_paired_rollout_diff_slide44():
    v1 = np.array([True] * 38 + [True] * 3 + [False] * 7 + [False] * 2)
    v2 = np.array([True] * 38 + [False] * 3 + [True] * 7 + [False] * 2)
    res = diagnosis.paired_rollout_diff(v1, v2)
    assert res["discordant_pairs"] == 10
    assert res["net_gain_rate"] == pytest.approx(0.08)


def test_oracle_bottleneck_attribution_slide94():
    # Slide 94: Gốc 62%, Nhận thức chuẩn 81%, Theo dõi chuẩn 64%, Ước lượng chuẩn 66%
    out = diagnosis.oracle_bottleneck_attribution(0.62, {"tracking": 0.64, "perception": 0.81, "estimation": 0.66})
    assert out["top_bottleneck"] == "perception"
    assert out["top_gain"] == pytest.approx(0.19)
    assert list(out["gains"].keys()) == ["perception", "estimation", "tracking"]


def test_scene_cluster_bootstrap_ci_wider_than_naive():
    ep_s = np.array([1] * 28 + [0] * 12, dtype=float)
    cids = np.repeat(np.arange(10), 4)
    lo, hi = diagnosis.scene_cluster_bootstrap_ci(ep_s, cids, n_boot=500, seed=42)
    w_lo, w_hi = diagnosis.wilson_interval(28, 40)
    assert (hi - lo) > (w_hi - w_lo), "Bootstrap theo cụm cảnh tương quan phải rộng hơn khoảng Wilson giả định độc lập"
