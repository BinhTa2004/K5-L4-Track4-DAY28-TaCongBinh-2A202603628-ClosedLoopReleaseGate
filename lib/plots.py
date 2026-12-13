"""Vẽ biểu đồ minh chứng cho lab t4d28 (Buổi 13: Đánh giá vòng kín & Cổng phát hành)."""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_open_vs_closed(open_l2: dict, closed_scores: dict, out_path: Path) -> None:
    planners = ["EgoMLP", "PercMLP", "PercMLP_plus", "SafeRule", "ConstVel"]
    ol = [open_l2[p] for p in planners]
    cl = [closed_scores[p] for p in planners]

    x = np.arange(len(planners))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 3.9), dpi=130)
    ax1.bar(x, ol, color="#d97706", width=0.52)
    ax1.set_xticks(x, planners, rotation=15)
    ax1.set_ylabel("Sai số L2 vòng hở (m · càng thấp càng bám log)")
    ax1.set_title("CP2 · Xếp hạng Vòng Hở (EgoMLP hạng 1!)")
    ax1.grid(axis="y", alpha=0.25)

    ax2.bar(x, cl, color="#1f5aa6", width=0.52)
    ax2.set_xticks(x, planners, rotation=15)
    ax2.set_ylabel("Điểm lái Vòng Kín (0..1 · càng cao càng an toàn)")
    ax2.set_ylim(0, 1.08)
    ax2.set_title("CP2 · Xếp hạng Vòng Kín (Đảo ngược thứ hạng!)")
    ax2.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_cutin_grids(gaps: np.ndarray, delays_ms: np.ndarray, grid_perc: np.ndarray, grid_safe: np.ndarray, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 3.9), dpi=130)
    for ax, mat, title in (
        (ax1, grid_perc, "PercMLP (BC từ log êm)"),
        (ax2, grid_safe, "PercMLP_plus (sau DAgger vòng kín)"),
    ):
        im = ax.imshow(mat, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(np.arange(len(gaps)), [f"{g:.1f}" for g in gaps])
        ax.set_yticks(np.arange(len(delays_ms)), [f"{int(d)}" for d in delays_ms])
        ax.set_xlabel("Khoảng hở lúc cắt ngang (m)")
        ax.set_ylabel("Độ trễ nhận thức + điều khiển (ms)")
        crash_pct = float(np.mean(mat > 0.5)) * 100
        ax.set_title(f"{title}\nVa chạm: {crash_pct:.0f}% số ô")
    fig.colorbar(im, ax=[ax1, ax2], fraction=0.025, pad=0.03, label="1 = Va chạm · 0 = An toàn")
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_oracle_and_latency(oracle_info: dict, stress_curve: dict, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 3.9), dpi=130)

    mods = list(oracle_info["gains"].keys())
    gains = [oracle_info["gains"][k] * 100 for k in mods]
    ax1.barh(mods, gains, color="#2e7d6b", height=0.48)
    ax1.set_xlabel("Mức tăng tỷ lệ thành công khi thay bằng Oracle (+điểm %)")
    ax1.set_title(f"CP4 · Oracle Substitution (Nút thắt #1: {oracle_info['top_bottleneck']})")
    ax1.grid(axis="x", alpha=0.25)

    delays = stress_curve["delays_ms"]
    ax2.plot(delays, [v * 100 for v in stress_curve["v1_success"]], "o--", color="#64748b", lw=2, label="v1 (det-v1 + SafeRule)")
    ax2.plot(delays, [v * 100 for v in stress_curve["v2_unpatched_det"]], "s-", color="#dc2626", lw=2, label="v2 chưa tối ưu trễ det-v2")
    ax2.plot(delays, [v * 100 for v in stress_curve["v2_patched"]], "^-", color="#1f5aa6", lw=2, label="v2 đã sửa (staged patch)")
    ax2.set_xlabel("Độ trễ cộng thêm (ms)")
    ax2.set_ylabel("Tỷ lệ thành công vòng kín (%)")
    ax2.set_title("CP5 · Stress-test độ trễ (lợi thế đảo chiều ở 200 ms)")
    ax2.set_ylim(0, 105)
    ax2.grid(alpha=0.25)
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_release_gate_matrix(gate_summary: dict, out_path: Path) -> None:
    cands = list(gate_summary.keys())
    rules = list(gate_summary[cands[0]]["rules"].keys())
    mat = np.array([[1.0 if gate_summary[c]["rules"][r] else 0.0 for r in rules] for c in cands])

    fig, ax = plt.subplots(figsize=(8.2, 3.3), dpi=130)
    ax.imshow(mat, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(np.arange(len(rules)), rules, rotation=20, ha="right")
    y_labels = [f"{c}\n→ {gate_summary[c]['decision']}" for c in cands]
    ax.set_yticks(np.arange(len(cands)), y_labels)
    for i in range(len(cands)):
        for j in range(len(rules)):
            txt = "ĐẠT" if mat[i, j] > 0.5 else "CHẶN"
            ax.text(j, i, txt, ha="center", va="center", fontweight="bold",
                    color="#0f172a" if mat[i, j] > 0.5 else "#ffffff", fontsize=9)
    ax.set_title("CP5 · Bảng Cổng Phát Hành 6 Quy Tắc")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
