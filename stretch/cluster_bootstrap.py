"""So sánh bootstrap theo lượt và theo cụm cảnh trên cùng một bộ dữ liệu."""

import argparse
from pathlib import Path

import numpy as np

from lib.io import load_pack
from lib.sim import run_episode
from starter.diagnosis import scene_cluster_bootstrap_ci


def compare_intervals(data_path: Path, seed: int) -> dict:
    scenarios = load_pack(data_path).scenarios
    cluster_ids = scenarios["cluster_id"]
    n_episodes = len(cluster_ids)
    n_clusters = len(np.unique(cluster_ids))
    if (n_episodes, n_clusters) != (60, 15):
        raise ValueError("ST1 cần 60 lượt thuộc 15 cụm cảnh")

    # v2_dagger_only dùng PercMLP_plus với det-v2 chưa vá.
    fields = ("v_init", "t_cut", "gap_cut", "v_lead", "gap_rear")
    successes = np.empty(n_episodes, dtype=float)
    for i in range(n_episodes):
        scenario = {field: float(scenarios[field][i]) for field in fields}
        episode = run_episode(
            "PercMLP_plus",
            scenario,
            follower_mode="reactive",
            det_detect_delay_s=float(scenarios["v2_delay"][i]),
            det_missed=bool(scenarios["v2_missed"][i]),
        )
        successes[i] = episode["success"]

    n_boot = 10_000
    rng = np.random.default_rng(seed)
    episode_samples = rng.choice(successes, size=(n_boot, n_episodes), replace=True)
    episode_ci = np.quantile(episode_samples.mean(axis=1), [0.025, 0.975])
    cluster_ci = scene_cluster_bootstrap_ci(successes, cluster_ids, n_boot=n_boot, seed=seed)
    return {
        "successes": int(successes.sum()),
        "episodes": n_episodes,
        "clusters": n_clusters,
        "episode_ci": episode_ci,
        "cluster_ci": cluster_ci,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("tests/fixtures/P1"))
    parser.add_argument("--seed", type=int, default=13)
    args = parser.parse_args()

    result = compare_intervals(args.data, args.seed)
    print(f"{args.data}: {result['successes']}/{result['episodes']} lượt đạt, {result['clusters']} cụm")
    for label, key in (("Theo lượt", "episode_ci"), ("Theo cụm", "cluster_ci")):
        low, high = result[key]
        print(f"{label}: [{low:.4f}, {high:.4f}], độ rộng {high - low:.4f}")


if __name__ == "__main__":
    main()
