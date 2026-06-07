"""AA experiment simulator — both groups use identical baseline parameters.

AA experiments validate the traffic splitting system: since both groups
should behave identically (no treatment effect), any "significant" result
is a false positive. Running many AA iterations measures the Type I error
rate of the statistical testing pipeline.
"""
from collections import defaultdict
from typing import Any

import numpy as np

from app.services.assignment import assign_group
from app.services.stats import two_proportion_test, welch_t_test


def _safe_div(a: float, b: float) -> float:
    """Safe division with zero-guard."""
    return float(a / b) if b else 0.0


def simulate_aa_experiment(experiment: dict[str, Any]) -> dict[str, Any]:
    """Run a single AA experiment simulation.

    Both groups use identical baseline parameters — no treatment lift
    is applied. Any observed difference is purely due to random chance,
    allowing measurement of the false-positive rate.

    Returns:
        Dict with group-level metrics, p-values, false_positive flag,
        and the raw records for persistence.
    """
    seed = abs(hash(experiment["experiment_id"])) % (2**32)
    rng = np.random.default_rng(seed)

    sample_size = experiment["sample_size"]
    treatment_ratio = experiment["treatment_ratio"]
    hash_algo = experiment.get("hash_algorithm", "md5")

    # Generate user attributes
    genders = rng.choice(["male", "female"], size=sample_size, p=[0.52, 0.48])
    devices = rng.choice(["iOS", "Android", "Web"], size=sample_size, p=[0.40, 0.35, 0.25])
    active_levels = rng.choice(["high", "medium", "low"], size=sample_size, p=[0.20, 0.50, 0.30])
    is_new_users = rng.random(size=sample_size) < 0.25

    records = []

    for i in range(sample_size):
        user_id = f"USER_{i:06d}"
        gender = genders[i]
        device = devices[i]
        active = active_levels[i]
        is_new = bool(is_new_users[i])

        # Both groups use the SAME baseline params (no treatment effect!)
        group = assign_group(
            user_id, experiment["experiment_id"],
            treatment_ratio, hash_algo
        )

        ctr = experiment["baseline_ctr"]
        cvr = experiment["baseline_cvr"]
        avg_duration = experiment["baseline_duration"]

        # Segment effects (applied equally to both groups)
        if active == "high":
            ctr *= 1.5; cvr *= 1.3; avg_duration *= 1.4
        elif active == "medium":
            ctr *= 1.1; cvr *= 1.1; avg_duration *= 1.1

        if device == "iOS":
            ctr *= 1.1; avg_duration *= 1.1
        elif device == "Web":
            ctr *= 0.92

        if is_new:
            ctr *= 0.90; cvr *= 0.85; avg_duration *= 0.85

        # Clamp to valid ranges
        ctr = float(np.clip(ctr, 0.001, 0.95))
        cvr = float(np.clip(cvr, 0.001, 0.95))
        avg_duration = float(max(avg_duration, 1.0))

        # Simulate behaviors
        clicked = int(rng.random() < ctr)
        ordered = int(clicked and rng.random() < cvr)
        duration = float(max(1.0, rng.normal(loc=avg_duration, scale=avg_duration * 0.35)))
        leave_10s = int(duration < 10)
        revenue = float(ordered * rng.gamma(shape=2.0, scale=50.0))

        records.append({
            "user_id": user_id,
            "group": group,
            "gender": str(gender),
            "device": str(device),
            "active_level": str(active),
            "is_new_user": is_new,
            "clicked": clicked,
            "ordered": ordered,
            "duration": duration,
            "leave_10s": leave_10s,
            "revenue": revenue,
        })

    # Split by assigned group
    control = [r for r in records if r["group"] == "control"]
    treatment = [r for r in records if r["group"] == "treatment"]

    # Run statistical tests
    ctr_test = two_proportion_test(
        sum(r["clicked"] for r in control), max(len(control), 1),
        sum(r["clicked"] for r in treatment), max(len(treatment), 1),
    )
    dur_test = welch_t_test(
        np.array([r["duration"] for r in control]),
        np.array([r["duration"] for r in treatment]),
    )

    # A false positive occurs if either test is significant at alpha=0.05
    p_value = min(ctr_test["p_value"], dur_test["p_value"])
    is_false_positive = bool(p_value < 0.05)

    result = {
        "control_count": len(control),
        "treatment_count": len(treatment),
        "control_ctr": _safe_div(sum(r["clicked"] for r in control), len(control)),
        "treatment_ctr": _safe_div(sum(r["clicked"] for r in treatment), len(treatment)),
        "control_avg_duration": float(np.mean([r["duration"] for r in control])) if control else 0,
        "treatment_avg_duration": float(np.mean([r["duration"] for r in treatment])) if treatment else 0,
        "p_value": p_value,
        "is_false_positive": is_false_positive,
        "records_to_save": records,
    }
    return result
