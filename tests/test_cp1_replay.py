"""Test công khai cho CP1: phát lại nhật ký, kiểm thẻ kê khai, trễ thời gian thực (B1) và lát cắt."""
from __future__ import annotations

import numpy as np
import pytest

from starter import replay


def test_b1_realtime_drop_rate_per_frame():
    # Trung bình = 27.0 ms < 33.3 ms, nhưng khung 42.0 ms vẫn bị rớt ở 30 Hz!
    lats = np.array([20.0, 22.0, 24.0, 42.0])
    assert replay.realtime_drop_rate(lats, budget_ms=33.3) == pytest.approx(0.25)


def test_validate_manifest(p1_pack):
    ok = replay.validate_manifest(p1_pack.manifests["valid_manifest"])
    assert ok["valid"] is True and ok["missing"] == []

    bad = replay.validate_manifest(p1_pack.manifests["incomplete_manifest"])
    assert bad["valid"] is False and len(bad["missing"]) >= 1


def test_compare_replay_outputs(p1_pack):
    R = p1_pack.replay
    c_gpu = replay.compare_replay_outputs(R["ref_scores"], R["gpu_rerun_scores"], atol=1e-4)
    assert c_gpu["within_tol"] is True

    c_bug = replay.compare_replay_outputs(R["ref_scores"], R["buggy_order_scores"], atol=1e-4)
    assert c_bug["within_tol"] is False
    assert c_bug["max_abs_diff"] > 0.10


def test_perception_slice_diff_detects_occluded_regression(p1_pack):
    diff = replay.perception_slice_diff(
        p1_pack.manifests["v1_slice_recalls"],
        p1_pack.manifests["v2_slice_recalls"],
        max_regression=0.02,
    )
    assert "day_occluded" in diff["regressed_slices"]
    assert diff["deltas"]["night_rain"] > 0.30
