"""So sánh CEM và Monte Carlo đều với tổng ngân sách 120 lượt mô phỏng."""

import argparse
from dataclasses import dataclass

import numpy as np

from lib.sim import run_episode
from starter.scenarios import min_ttc


@dataclass(frozen=True)
class Trial:
    params: tuple[float, float, float]
    collided: bool
    ttc: float

    @property
    def failed(self) -> bool:
        return self.collided or self.ttc < 0.4

    @property
    def severity(self) -> tuple[bool, float]:
        return not self.collided, self.ttc


def simulate(point: np.ndarray) -> Trial:
    speed, gap, delay = map(float, point)
    episode = run_episode(
        "PercMLP_plus",
        {"v_init": speed, "t_cut": 2.0, "gap_cut": gap, "v_lead": 0.05},
        follower_mode="reactive",
        extra_delay_s=delay,
    )
    ttc = min_ttc(episode["gaps_m"], episode["ego_speeds"], episode["lead_speeds"])
    return Trial((speed, gap, delay), bool(episode["collided"]), ttc)


def search_cem(rng: np.random.Generator, low: np.ndarray, high: np.ndarray) -> list[Trial]:
    batch_size = 10
    points = rng.uniform(low, high, size=(batch_size, len(low)))
    min_spread = (high - low) * 0.05
    history = []
    for round_index in range(6):
        batch = [simulate(point) for point in points]
        history.extend(batch)
        if round_index == 5:
            break
        elite = np.array([trial.params for trial in sorted(batch, key=lambda trial: trial.severity)[:3]])
        spread = np.maximum(elite.std(axis=0), min_spread)
        points = np.clip(rng.normal(elite.mean(axis=0), spread, size=points.shape), low, high)
    return history


def print_summary(label: str, trials: list[Trial]) -> None:
    failures = [i for i, trial in enumerate(trials, start=1) if trial.failed]
    crashes = sum(trial.collided for trial in trials)
    worst = min(trials, key=lambda trial: trial.severity)
    speed, gap, delay = worst.params
    first = failures[0] if failures else "không gặp"
    print(f"{label}: {len(failures)}/{len(trials)} ca lỗi, {crashes} va chạm, lỗi đầu tiên: {first}")
    print(
        f"  Ca xấu nhất: v_init={speed:.4f} m/s, gap_cut={gap:.4f} m, "
        f"extra_delay_s={delay:.4f} s, TTC={worst.ttc:.4f} s"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--max-delay", type=float, default=0.8)
    args = parser.parse_args()
    if not 0.0 < args.max_delay <= 0.8:
        parser.error("--max-delay phải nằm trong (0, 0.8]")

    low = np.array([1.55, 1.35, 0.0])
    high = np.array([1.95, 3.35, args.max_delay])
    cem_seed, uniform_seed = np.random.SeedSequence(args.seed).spawn(2)
    cem = search_cem(np.random.default_rng(cem_seed), low, high)
    uniform_points = np.random.default_rng(uniform_seed).uniform(low, high, size=(60, len(low)))
    uniform = [simulate(point) for point in uniform_points]
    print_summary("CEM", cem)
    print_summary("Monte Carlo đều", uniform)


if __name__ == "__main__":
    main()
