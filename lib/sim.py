"""Trình mô phỏng vòng kín hành lang robot giao hàng (hộp đen cho sẵn — học viên không phải viết vật lý).

Mô phỏng chuyển động dọc hành lang ở bước dt = 0.05 s (220 bước = 11.0 s):
  - Robot giao hàng (ego) xuất phát ở x = 0, tốc độ v_init (1.4–2.0 m/s), đích ở x_goal = 12.5 m.
  - Vật cản phía trước (người đi bộ / xe đạp từ góc khuất) xuất hiện lúc t_cut cách mũi robot gap_cut (m),
    di chuyển cùng chiều ở tốc độ chậm v_lead (0.0–0.6 m/s).
  - Một xe đẩy/xe đạp đi phía sau robot cách gap_rear (m), chạy ở chế độ:
      * "replay"  : lặp đúng tốc độ không đổi đã ghi trong nhật ký (gây va chạm đuôi giả khi robot phanh sớm!)
      * "reactive": tác nhân phản ứng kiểu IDM, biết giảm tốc giữ khoảng cách khi robot phía trước phanh.
"""
from __future__ import annotations

import numpy as np

PLANNER_NAMES = ("ConstVel", "EgoMLP", "PercMLP", "SafeRule", "PercMLP_plus")


def planner_command(
    planner: str,
    v_ego: float,
    v_hist_mean: float,
    obs_gap: float | None,
    obs_v_lead: float | None,
    v_cruise: float = 1.65,
) -> float:
    """Trả gia tốc lệnh a_cmd trong [-2.4, +1.0] m/s² của từng họ planner."""
    if planner == "ConstVel":
        return 0.0

    if planner == "EgoMLP":
        # Bẫy shortcut vòng hở (Slide 30–33): chỉ đọc đà tốc độ cũ của chính robot, không nhìn vật cản!
        # Trên đường trống, tự giảm tốc dần do thiên lệch trung bình trong log phanh.
        a = 0.9 * (v_hist_mean - v_ego) - 0.16 * max(v_ego - 0.35, 0.0)
        return float(np.clip(a, -2.4, 1.0))

    if planner == "PercMLP":
        # Học bắt chước (BC) trên nhật ký thường ngày: người điều khiển hiếm khi phanh quá 0.68 m/s²,
        # nên gặp tình huống cắt ngang sát (covariate shift) sẽ phanh không đủ mạnh!
        if obs_gap is None:
            a = 0.7 * (v_cruise - v_ego)
        else:
            v_close = max(0.0, v_ego - (obs_v_lead or 0.0))
            a = 0.55 * (obs_gap - 1.45) - 0.40 * v_close
            a = max(a, -0.68)  # trần phanh học vẹt từ log êm
        return float(np.clip(a, -0.68, 1.0))

    if planner == "PercMLP_plus":
        # Đã huấn luyện bù vòng kín bằng DAgger trên các ca cắt ngang sát
        if obs_gap is None:
            a = 0.75 * (v_cruise - v_ego)
        else:
            v_close = max(0.0, v_ego - (obs_v_lead or 0.0))
            desired_gap = 1.15 + 0.75 * v_ego
            req = (v_close * v_close) / (2.0 * max(obs_gap - 0.35, 0.15))
            a = 0.65 * (obs_gap - desired_gap) - 1.15 * req
        return float(np.clip(a, -2.35, 1.0))

    if planner == "SafeRule":
        # Luật giữ khoảng cách an toàn kiểu IDM đang chạy trên bản v1
        s0, th, a_max, b_comf = 1.10, 0.90, 0.85, 1.50
        free_term = 1.0 - (max(v_ego, 0.0) / max(v_cruise, 0.1)) ** 4
        if obs_gap is None:
            return float(np.clip(a_max * free_term, -2.4, 1.0))
        dv = v_ego - (obs_v_lead or 0.0)
        s_star = s0 + max(0.0, v_ego * th + (v_ego * dv) / (2.0 * np.sqrt(a_max * b_comf)))
        eff_gap = max(obs_gap, 0.08)
        a = a_max * (free_term - (s_star / eff_gap) ** 2)
        return float(np.clip(a, -2.4, 1.0))

    raise ValueError(f"Không nhận diện được planner: {planner}")


def run_episode(
    planner: str,
    scenario: dict,
    follower_mode: str = "reactive",
    extra_delay_s: float = 0.0,
    det_detect_delay_s: float = 0.0,
    det_missed: bool = False,
    shield_ttc_s: float | None = None,
    shield_brake: float = 2.2,
) -> dict:
    """Chạy 1 lượt mô phỏng vòng kín 11.0 s (220 bước, dt = 0.05 s) và trả kết quả chi tiết."""
    dt = 0.05
    n_steps = 220
    x_goal = 12.5
    cross_duration = float(scenario.get("cross_duration", 2.4))

    v_ego = float(scenario["v_init"])
    x_ego = 0.0
    t_cut = float(scenario["t_cut"])
    gap_cut = float(scenario["gap_cut"])
    v_lead = float(scenario["v_lead"])
    gap_rear_init = float(scenario.get("gap_rear", 2.7))

    x_rear = -gap_rear_init
    v_rear = v_ego

    lead_active = False
    x_lead = 1e6
    total_delay_steps = max(0, int(round((float(scenario.get("base_delay_s", 0.10)) + extra_delay_s) / dt)))
    cmd_queue = [0.0] * (total_delay_steps + 1)
    v_hist = [v_ego] * 15

    front_collision = False
    rear_collision = False
    near_misses = 0
    hard_brakes = 0
    in_near_miss = False
    in_hard_brake = False

    gaps_trace = []
    ego_v_trace = []
    lead_v_trace = []

    for step_idx in range(n_steps):
        t = step_idx * dt
        if (not lead_active) and (t_cut <= t < t_cut + cross_duration):
            lead_active = True
            x_lead = x_ego + gap_cut
        elif lead_active and t >= t_cut + cross_duration:
            # Người đi bộ / xe đạp đã băng qua khỏi hành lang -> đường phía trước thông thoáng trở lại
            lead_active = False

        # Quan sát sau khi qua bộ nhận thức
        obs_gap = None
        obs_v = None
        if lead_active and (not det_missed) and (t >= t_cut + det_detect_delay_s):
            obs_gap = x_lead - x_ego
            obs_v = v_lead

        a_raw = planner_command(planner, v_ego, float(np.mean(v_hist[-12:])), obs_gap, obs_v)
        # Lá chắn an toàn khi chạy (runtime safety shield): nếu bật shield_ttc_s và TTC cảm nhận < ngưỡng -> phanh khẩn
        if shield_ttc_s is not None and obs_gap is not None:
            v_cl_obs = v_ego - (obs_v or 0.0)
            ttc_obs = (obs_gap / v_cl_obs) if v_cl_obs > 1e-4 else float("inf")
            if ttc_obs < float(shield_ttc_s):
                a_raw = min(a_raw, -abs(float(shield_brake)))
        cmd_queue.append(a_raw)
        a_exec = cmd_queue.pop(0)

        if a_exec < -1.95:
            if not in_hard_brake:
                hard_brakes += 1
                in_hard_brake = True
        else:
            in_hard_brake = False

        # Cập nhật trạng thái robot
        v_ego = max(0.0, v_ego + a_exec * dt)
        x_ego += v_ego * dt
        v_hist.append(v_ego)

        # Cập nhật vật cản phía trước
        if lead_active:
            x_lead += v_lead * dt
            true_gap = x_lead - x_ego
            gaps_trace.append(true_gap)
            ego_v_trace.append(v_ego)
            lead_v_trace.append(v_lead)

            if true_gap <= 0.0:
                front_collision = True
                break
            v_close = v_ego - v_lead
            if v_close > 1e-4 and (true_gap / v_close) < 0.75:
                if not in_near_miss:
                    near_misses += 1
                    in_near_miss = True
            else:
                in_near_miss = False

        # Cập nhật tác nhân đi phía sau
        rear_gap = x_ego - x_rear
        if follower_mode == "replay":
            a_rear = 0.0
        elif follower_mode == "reactive":
            dv_r = v_rear - v_ego
            s_star = 0.75 + max(0.0, v_rear * 0.75 + (v_rear * dv_r) / (2.0 * np.sqrt(1.1 * 1.8)))
            free_r = 1.0 - (max(v_rear, 0.0) / max(float(scenario["v_init"]), 0.2)) ** 4
            a_rear = float(np.clip(1.1 * (free_r - (s_star / max(rear_gap, 0.08)) ** 2), -2.5, 0.9))
        else:
            raise ValueError(f"follower_mode không hợp lệ: {follower_mode}")

        v_rear = max(0.0, v_rear + a_rear * dt)
        x_rear += v_rear * dt
        if x_ego - x_rear <= 0.0:
            rear_collision = True
            break

    collided = front_collision or rear_collision
    progress = float(np.clip(x_ego / x_goal, 0.0, 1.0))
    success = (not collided) and (progress >= 0.78)
    return {
        "collided": collided,
        "front_collision": front_collision,
        "rear_collision": rear_collision,
        "progress": progress,
        "near_misses": near_misses,
        "hard_brakes": hard_brakes,
        "stop_line_violations": 0,
        "success": success,
        "gaps_m": np.asarray(gaps_trace, dtype=float),
        "ego_speeds": np.asarray(ego_v_trace, dtype=float),
        "lead_speeds": np.asarray(lead_v_trace, dtype=float),
    }


def predict_openloop_window(planner: str, v_history: np.ndarray, obs_gap: float, obs_v_lead: float) -> np.ndarray:
    """Dự đoán quãng đường đi thêm tại mốc 1 s, 2 s, 3 s từ một cửa sổ nhật ký (vòng hở)."""
    dt = 0.1
    v = float(v_history[-1])
    vh = list(np.asarray(v_history, dtype=float))
    x = 0.0
    gap = float(obs_gap) if obs_gap < 50.0 else None
    out = []
    for step_i in range(1, 31):
        a = planner_command(planner, v, float(np.mean(vh[-10:])), gap, float(obs_v_lead))
        v = max(0.0, v + a * dt)
        x += v * dt
        vh.append(v)
        if gap is not None:
            gap = max(0.1, gap + (float(obs_v_lead) - v) * dt)
        if step_i in (10, 20, 30):
            out.append(x)
    return np.asarray(out, dtype=float)


def run_custom_policy_episode(policy_fn, scenario: dict) -> dict:
    """Chạy 1 lượt mô phỏng vòng kín thực tế cho hàm điều khiển mở `policy_fn(obs)` của học viên."""
    dt = 0.05
    n_steps = 220
    x_goal = float(scenario.get("x_goal", 12.5))
    v_cruise = float(scenario.get("v_cruise", 1.65))
    cross_duration = float(scenario.get("cross_duration", 2.4))
    brake_eff = float(scenario.get("brake_eff", 1.0))
    road_wet = bool(scenario.get("road_wet", False))
    noise_std = float(scenario.get("sensor_noise_std", 0.0))
    drop_p = float(scenario.get("frame_drop_p", 0.0))
    sudden_stop_t = scenario.get("sudden_stop_t")
    rng = np.random.default_rng(int(scenario.get("seed", 0)))

    v_ego = float(scenario["v_init"])
    x_ego = 0.0
    t_cut = float(scenario["t_cut"])
    gap_cut = float(scenario["gap_cut"])
    v_lead = float(scenario["v_lead"])
    x_rear = -float(scenario.get("gap_rear", 2.6))
    v_rear = v_ego

    delay_s = float(scenario.get("base_delay_s", 0.10))
    delay_steps = max(0, int(round(delay_s / dt)))
    cmd_queue = [0.0] * (delay_steps + 1)
    v_hist = [v_ego] * 15

    lead_active = False
    x_lead = 1e6
    last_obs_gap = None
    last_obs_v = None
    obs_age_s = 0.0

    front_collision = False
    rear_collision = False
    near_misses = 0
    hard_brakes = 0
    in_near = False
    in_hard = False

    for step_i in range(n_steps):
        t = step_i * dt
        if (not lead_active) and (t_cut <= t < t_cut + cross_duration):
            lead_active = True
            x_lead = x_ego + gap_cut
            last_obs_gap = None
            obs_age_s = 0.0
        elif lead_active and t >= t_cut + cross_duration:
            lead_active = False
            last_obs_gap = None
            last_obs_v = None
            obs_age_s = 0.0

        cur_v_lead = 0.0 if (sudden_stop_t is not None and t >= float(sudden_stop_t)) else v_lead

        if lead_active:
            if last_obs_gap is None or rng.random() >= drop_p:
                noisy_gap = max(0.05, (x_lead - x_ego) + (float(rng.normal(0.0, noise_std)) if noise_std > 0 else 0.0))
                last_obs_gap = noisy_gap
                last_obs_v = cur_v_lead
                obs_age_s = 0.0
            else:
                obs_age_s += dt
        obs = {
            "v_ego": float(v_ego),
            "v_cruise": v_cruise,
            "obs_gap": last_obs_gap,
            "obs_v_lead": last_obs_v,
            "obs_age_s": float(obs_age_s),
            "est_delay_s": delay_s,
            "road_wet": road_wet,
            "base_perc_cmd": planner_command("PercMLP", v_ego, float(np.mean(v_hist[-12:])), last_obs_gap, last_obs_v, v_cruise),
        }
        a_cmd = float(np.clip(float(policy_fn(obs)), -2.4, 1.0))
        cmd_queue.append(a_cmd)
        a_exec = cmd_queue.pop(0)
        if a_exec < 0.0:
            a_exec = a_exec * brake_eff

        if a_exec < -1.95:
            if not in_hard:
                hard_brakes += 1
                in_hard = True
        else:
            in_hard = False

        v_ego = max(0.0, v_ego + a_exec * dt)
        x_ego += v_ego * dt
        v_hist.append(v_ego)

        if lead_active:
            x_lead += cur_v_lead * dt
            true_gap = x_lead - x_ego
            if true_gap <= 0.0:
                front_collision = True
                break
            vc = v_ego - cur_v_lead
            if vc > 1e-4 and (true_gap / vc) < 0.70:
                if not in_near:
                    near_misses += 1
                    in_near = True
            else:
                in_near = False

        # Tác nhân đi sau phản ứng
        rg = x_ego - x_rear
        dv_r = v_rear - v_ego
        s_star = 0.75 + max(0.0, v_rear * 0.75 + (v_rear * dv_r) / (2.0 * np.sqrt(1.1 * 1.8)))
        free_r = 1.0 - (max(v_rear, 0.0) / max(float(scenario["v_init"]), 0.2)) ** 4
        a_rear = float(np.clip(1.1 * (free_r - (s_star / max(rg, 0.08)) ** 2), -2.5, 0.9))
        v_rear = max(0.0, v_rear + a_rear * dt)
        x_rear += v_rear * dt
        if x_ego - x_rear <= 0.0:
            rear_collision = True
            break

    collided = front_collision or rear_collision
    progress = float(np.clip(x_ego / x_goal, 0.0, 1.0))
    return {
        "collided": collided,
        "front_collision": front_collision,
        "rear_collision": rear_collision,
        "progress": progress,
        "near_misses": near_misses,
        "hard_brakes": hard_brakes,
        "stop_line_violations": 0,
        "success": (not collided) and (progress >= 0.80),
    }
