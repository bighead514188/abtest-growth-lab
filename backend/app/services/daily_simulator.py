"""Daily time-slice experiment simulation with cumulative trend tracking.

Simulates experiment metrics day-by-day, accumulating user populations
and computing cumulative metrics for trend visualization. Results are
persisted to the daily_metrics table for chart rendering.
"""
from collections import defaultdict
from typing import Any
import numpy as np
from app.services.assignment import assign_group


def _safe_div(a: float, b: float) -> float:
    """Safe division with zero-guard."""
    return float(a / b) if b else 0.0


def simulate_daily_experiment(experiment: dict[str, Any],
                               num_days: int = 7,
                               seed_override: int | None = None) -> list[dict]:
    """Simulate experiment with daily time slices, returning cumulative metrics.

    Each day generates a fresh batch of users, accumulates them with
    previous days, and computes running metric totals. Results are
    also persisted to the database.

    Args:
        experiment: Experiment configuration dict.
        num_days: Number of days to simulate (1-90).
        seed_override: Optional fixed seed for reproducibility.

    Returns:
        List of daily result dicts with control/treatment cumulative metrics.
    """
    seed = seed_override if seed_override is not None else abs(hash(experiment["experiment_id"])) % (2**32)
    rng = np.random.default_rng(seed)
    sample_size = experiment["sample_size"]
    daily_users = sample_size // num_days

    # Extract experiment parameters
    baseline_ctr = experiment["baseline_ctr"]
    baseline_cvr = experiment["baseline_cvr"]
    baseline_duration = experiment["baseline_duration"]
    treatment_ctr_lift = experiment["treatment_ctr_lift"]
    treatment_cvr_lift = experiment["treatment_cvr_lift"]
    treatment_duration_lift = experiment["treatment_duration_lift"]
    treatment_ratio = experiment["treatment_ratio"]
    hash_algo = experiment.get("hash_algorithm", "md5")
    enable_segment = experiment.get("enable_segment_effect", True)

    daily_control_users = []
    daily_treatment_users = []
    daily_results = []

    for day in range(1, num_days + 1):
        day_seed = seed + day * 10000
        day_rng = np.random.default_rng(day_seed)

        # Generate user attributes for this day
        genders = day_rng.choice(["male", "female"], size=daily_users, p=[0.52, 0.48])
        devices = day_rng.choice(["iPhone", "Android", "Web"], size=daily_users, p=[0.35, 0.45, 0.20])
        actives = day_rng.choice(["high", "mid", "low"], size=daily_users, p=[0.25, 0.45, 0.30])
        is_new = day_rng.random(size=daily_users) < 0.3

        control_users = []
        treatment_users = []

        for i in range(daily_users):
            user_id = f"daily_{day}_{i}"
            group = assign_group(
                user_id, experiment["experiment_id"],
                treatment_ratio, hash_algo
            )

            gender = genders[i]
            device = devices[i]
            active = actives[i]

            # Start with baseline rates
            ctr = baseline_ctr
            cvr = baseline_cvr
            avg_duration = baseline_duration

            # Activity level modifiers
            if active == "high":
                ctr *= 1.15; cvr *= 1.12; avg_duration *= 1.12
            elif active == "low":
                ctr *= 0.85; cvr *= 0.82; avg_duration *= 0.85

            # Device modifiers
            if device == "iPhone":
                ctr *= 1.05; avg_duration *= 1.03
            elif device == "Web":
                ctr *= 0.92

            # New user penalty
            if is_new:
                ctr *= 0.90; cvr *= 0.85; avg_duration *= 0.85

            # Treatment lift
            if group == "treatment":
                ctr *= 1 + treatment_ctr_lift
                cvr *= 1 + treatment_cvr_lift
                avg_duration *= 1 + treatment_duration_lift

                # Heterogeneous treatment effects
                if enable_segment:
                    if gender == "male":
                        ctr *= 1.08; avg_duration *= 1.05
                    else:
                        ctr *= 0.94; avg_duration *= 0.95

            # Clamp to valid ranges
            ctr = float(np.clip(ctr, 0.001, 0.95))
            cvr = float(np.clip(cvr, 0.001, 0.95))
            avg_duration = float(max(avg_duration, 1.0))

            # Simulate behaviors
            clicked = int(day_rng.random() < ctr)
            ordered = int(clicked and day_rng.random() < cvr)
            duration = float(max(1.0, day_rng.normal(loc=avg_duration, scale=avg_duration * 0.35)))
            leave_10s = int(duration < 10)
            revenue = float(ordered * day_rng.gamma(shape=2.0, scale=50.0))

            record = {
                "user_id": user_id, "group": group,
                "gender": str(gender), "device": str(device),
                "active_level": str(active), "is_new_user": is_new,
                "clicked": clicked, "ordered": ordered,
                "duration": duration, "leave_10s": leave_10s,
                "revenue": revenue,
            }
            if group == "control":
                control_users.append(record)
            else:
                treatment_users.append(record)

        # Accumulate across days
        daily_control_users.extend(control_users)
        daily_treatment_users.extend(treatment_users)

        def _summarize(records):
            """Compute cumulative summary for a group."""
            n = len(records)
            if n == 0:
                return {
                    "users": 0, "clicks": 0, "orders": 0,
                    "leave_10s": 0, "revenue": 0, "ctr": 0, "cvr": 0,
                    "total_cvr": 0, "leave_10s_rate": 0,
                    "avg_duration": 0, "arpu": 0,
                }
            clicks = sum(r["clicked"] for r in records)
            orders = sum(r["ordered"] for r in records)
            leave_10s = sum(r["leave_10s"] for r in records)
            revenue = sum(r["revenue"] for r in records)
            duration_vals = [r["duration"] for r in records]
            return {
                "users": n, "clicks": clicks, "orders": orders,
                "leave_10s": leave_10s, "revenue": revenue,
                "ctr": _safe_div(clicks, n),
                "cvr": _safe_div(orders, clicks) if clicks else 0.0,
                "total_cvr": _safe_div(orders, n),
                "leave_10s_rate": _safe_div(leave_10s, n),
                "avg_duration": float(np.mean(duration_vals)),
                "arpu": _safe_div(revenue, n),
            }

        c_sum = _summarize(daily_control_users)
        t_sum = _summarize(daily_treatment_users)

        daily_results.append({
            "day": day,
            "control_users": c_sum["users"],
            "treatment_users": t_sum["users"],
            "control_ctr": c_sum["ctr"],
            "treatment_ctr": t_sum["ctr"],
            "control_cvr": c_sum["cvr"],
            "treatment_cvr": t_sum["cvr"],
            "control_total_cvr": c_sum["total_cvr"],
            "treatment_total_cvr": t_sum["total_cvr"],
            "control_avg_duration": c_sum["avg_duration"],
            "treatment_avg_duration": t_sum["avg_duration"],
            "control_leave_10s_rate": c_sum["leave_10s_rate"],
            "treatment_leave_10s_rate": t_sum["leave_10s_rate"],
            "control_arpu": c_sum["arpu"],
            "treatment_arpu": t_sum["arpu"],
        })

    # Persist daily metrics to database
    try:
        from app.database import SessionLocal
        from app.models import DailyMetricRecord
        db = SessionLocal()

        # Clear previous daily metrics for this experiment
        db.query(DailyMetricRecord).filter(
            DailyMetricRecord.experiment_id == experiment["experiment_id"]
        ).delete()

        for dr in daily_results:
            db.add(DailyMetricRecord(
                experiment_id=experiment["experiment_id"],
                day=dr["day"],
                group_name="control",
                users=dr["control_users"],
                ctr=dr["control_ctr"],
                cvr=dr["control_cvr"],
                total_cvr=dr["control_total_cvr"],
                leave_10s_rate=dr["control_leave_10s_rate"],
                avg_duration=dr["control_avg_duration"],
                arpu=dr["control_arpu"],
            ))
            db.add(DailyMetricRecord(
                experiment_id=experiment["experiment_id"],
                day=dr["day"],
                group_name="treatment",
                users=dr["treatment_users"],
                ctr=dr["treatment_ctr"],
                cvr=dr["treatment_cvr"],
                total_cvr=dr["treatment_total_cvr"],
                leave_10s_rate=dr["treatment_leave_10s_rate"],
                avg_duration=dr["treatment_avg_duration"],
                arpu=dr["treatment_arpu"],
            ))
        db.commit()
        db.close()
    except Exception:
        pass  # Non-critical: daily metrics persistence failure should not crash simulation

    return daily_results
