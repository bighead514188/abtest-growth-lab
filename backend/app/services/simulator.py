"""User behavior simulation engine for A/B experiments.

Generates synthetic user populations with configurable attributes (gender,
device, activity level, new/returning), simulates click/order/duration/revenue
behaviors based on baseline rates and treatment lifts, then computes
metric results, segment analysis, and SRM checks.
"""
from collections import defaultdict
from typing import Any

import numpy as np

from app.services.assignment import assign_group
from app.services.stats import srm_check, two_proportion_test, welch_t_test


def _safe_div(a: float, b: float) -> float:
    """Safe division with zero-guard."""
    return float(a / b) if b else 0.0


def _relative_lift(control_value: float, treatment_value: float) -> float:
    """Compute relative lift: (treatment - control) / |control|."""
    return _safe_div(treatment_value - control_value, abs(control_value)) if control_value else 0.0


def _metric_value(records: list[dict[str, Any]], metric_name: str) -> float:
    """Compute a single metric value from user records."""
    if not records:
        return 0.0
    users = len(records)
    clicks = sum(r["clicked"] for r in records)
    orders = sum(r["ordered"] for r in records)
    leave_10s = sum(r["leave_10s"] for r in records)

    if metric_name == "ctr":
        return _safe_div(clicks, users)
    if metric_name == "cvr":
        return _safe_div(orders, clicks) if clicks else 0.0
    if metric_name == "total_cvr":
        return _safe_div(orders, users)
    if metric_name == "avg_duration":
        return float(np.mean([r["duration"] for r in records])) if records else 0.0
    if metric_name == "leave_10s_rate":
        return _safe_div(leave_10s, users)
    if metric_name == "arpu":
        return float(np.mean([r["revenue"] for r in records])) if records else 0.0
    raise ValueError(f"Unsupported metric: {metric_name}")


def _metric_test(control: list[dict[str, Any]], treatment: list[dict[str, Any]],
                 metric_name: str) -> dict[str, Any]:
    """Run the appropriate statistical test for a given metric type."""
    if metric_name == "ctr":
        return two_proportion_test(
            sum(r["clicked"] for r in control), len(control),
            sum(r["clicked"] for r in treatment), len(treatment),
        )
    if metric_name == "cvr":
        return two_proportion_test(
            sum(r["ordered"] for r in control), max(sum(r["clicked"] for r in control), 1),
            sum(r["ordered"] for r in treatment), max(sum(r["clicked"] for r in treatment), 1),
        )
    if metric_name == "total_cvr":
        return two_proportion_test(
            sum(r["ordered"] for r in control), len(control),
            sum(r["ordered"] for r in treatment), len(treatment),
        )
    if metric_name == "leave_10s_rate":
        return two_proportion_test(
            sum(r["leave_10s"] for r in control), len(control),
            sum(r["leave_10s"] for r in treatment), len(treatment),
        )
    if metric_name == "avg_duration":
        return welch_t_test(
            np.array([r["duration"] for r in control]),
            np.array([r["duration"] for r in treatment]),
        )
    if metric_name == "arpu":
        return welch_t_test(
            np.array([r["revenue"] for r in control]),
            np.array([r["revenue"] for r in treatment]),
        )
    raise ValueError(f"Unsupported metric: {metric_name}")


def _summarize_group(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate user records into group-level summary statistics."""
    users = len(records)
    clicks = sum(r["clicked"] for r in records)
    orders = sum(r["ordered"] for r in records)
    leave_10s = sum(r["leave_10s"] for r in records)
    revenue = sum(r["revenue"] for r in records)
    duration = [r["duration"] for r in records]
    return {
        "users": users,
        "exposures": users,
        "clicks": int(clicks),
        "orders": int(orders),
        "leave_10s": int(leave_10s),
        "revenue": float(revenue),
        "ctr": _safe_div(clicks, users),
        "cvr": _safe_div(orders, clicks) if clicks else 0.0,
        "total_cvr": _safe_div(orders, users),
        "leave_10s_rate": _safe_div(leave_10s, users),
        "avg_duration": float(np.mean(duration)) if duration else 0.0,
        "arpu": _safe_div(revenue, users),
    }


def _build_metric_result(
    control: list[dict[str, Any]], treatment: list[dict[str, Any]], metric_name: str
) -> dict[str, Any]:
    """Build a complete metric result dict with test statistics."""
    control_value = _metric_value(control, metric_name)
    treatment_value = _metric_value(treatment, metric_name)
    test_result = _metric_test(control, treatment, metric_name)
    return {
        "metric_name": metric_name,
        "control_value": control_value,
        "treatment_value": treatment_value,
        "absolute_diff": treatment_value - control_value,
        "relative_lift": _relative_lift(control_value, treatment_value),
        "p_value": test_result["p_value"],
        "ci_lower": test_result["ci_lower"],
        "ci_upper": test_result["ci_upper"],
        "is_significant": bool(test_result["p_value"] < 0.05),
        "method": test_result["method"],
    }


def simulate_experiment(
    experiment: dict[str, Any],
    return_events: bool = False,
    seed_override: int | None = None
) -> dict[str, Any]:
    """Run a full A/B experiment simulation.

    Generates a synthetic user population, applies treatment effects,
    computes per-metric statistics, segment breakdowns, and SRM checks.

    Args:
        experiment: Experiment configuration dict.
        return_events: If True, returns (result, events_tuple) instead of just result.
        seed_override: Optional fixed seed for reproducibility.

    Returns:
        Dict with group_summary, metric_results, srm, segment_results, and decision.
        If return_events is True, returns (result, events_list).
    """
    seed = seed_override if seed_override is not None else abs(hash(experiment["experiment_id"])) % (2**32)
    rng = np.random.default_rng(seed)

    # Generate user attributes
    genders = rng.choice(["male", "female"], size=experiment["sample_size"], p=[0.52, 0.48])
    devices = rng.choice(["iOS", "Android", "Web"], size=experiment["sample_size"], p=[0.40, 0.35, 0.25])
    active_levels = rng.choice(["high", "medium", "low"], size=experiment["sample_size"], p=[0.20, 0.50, 0.30])
    is_new_users = rng.random(size=experiment["sample_size"]) < 0.25

    if experiment.get("enable_srm_bug", False):
        # SRM bug: 1% of control users are incorrectly assigned to treatment
        flags = rng.choice([0, 1], size=experiment["sample_size"], p=[0.99, 0.01])

    records: list[dict[str, Any]] = []

    for i in range(experiment["sample_size"]):
        user_id = f"USER_{i:06d}"
        group = assign_group(user_id, experiment["experiment_id"],
                             experiment["treatment_ratio"],
                             experiment.get("hash_algorithm", "md5"))

        if experiment.get("enable_srm_bug", False) and group == "control" and flags[i]:
            group = "treatment"

        gender = genders[i]
        device = devices[i]
        active = active_levels[i]
        is_new = bool(is_new_users[i])

        # Start with baseline rates
        ctr = experiment["baseline_ctr"]
        cvr = experiment["baseline_cvr"]
        avg_duration = experiment["baseline_duration"]

        # Activity level multipliers
        if active == "high":
            ctr *= 1.5; cvr *= 1.3; avg_duration *= 1.4
        elif active == "medium":
            ctr *= 1.1; cvr *= 1.1; avg_duration *= 1.1
        elif active == "low":
            ctr *= 0.80; cvr *= 0.80; avg_duration *= 0.85

        # Device modifiers
        if device == "iOS":
            ctr *= 1.06; avg_duration *= 1.04
        elif device == "Web":
            ctr *= 0.92

        # New user penalty
        if is_new:
            ctr *= 0.90; cvr *= 0.85; avg_duration *= 0.85

        # Treatment lift
        if group == "treatment":
            ctr *= 1 + experiment["treatment_ctr_lift"]
            cvr *= 1 + experiment["treatment_cvr_lift"]
            avg_duration *= 1 + experiment["treatment_duration_lift"]

            # Treatment-specific segment effects (heterogeneous treatment)
            if experiment.get("enable_segment_effect", True):
                if gender == "male":
                    ctr *= 1.08
                    avg_duration *= 1.05
                else:
                    ctr *= 0.94
                    avg_duration *= 0.95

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

    # Split into control and treatment groups
    control = [r for r in records if r["group"] == "control"]
    treatment = [r for r in records if r["group"] == "treatment"]

    # Compute metrics for all standard metrics
    metrics = ["ctr", "cvr", "total_cvr", "avg_duration", "leave_10s_rate", "arpu"]
    metric_results = [_build_metric_result(control, treatment, metric) for metric in metrics]

    # Segment analysis (gender, device, activity level)
    segment_rows: list[dict[str, Any]] = []
    primary_metric = experiment["primary_metric"]
    for segment_key in ["gender", "device", "active_level"]:
        values = sorted(set(r[segment_key] for r in records))
        for value in values:
            c = [r for r in control if r[segment_key] == value]
            t = [r for r in treatment if r[segment_key] == value]
            if len(c) < 30 or len(t) < 30:
                continue
            segment_metric = _build_metric_result(c, t, primary_metric)
            segment_rows.append({
                "segment_key": segment_key,
                "segment_value": value,
                "control_users": len(c),
                "treatment_users": len(t),
                **segment_metric,
            })

    # SRM check
    srm = srm_check(
        control_count=len(control),
        treatment_count=len(treatment),
        control_ratio=experiment["control_ratio"],
        treatment_ratio=experiment["treatment_ratio"],
    )

    # Build decision based on primary and guardrail metrics
    primary_result = next(m for m in metric_results if m["metric_name"] == experiment["primary_metric"])
    guardrail_result = next(m for m in metric_results if m["metric_name"] == experiment["guardrail_metric"])

    if srm["has_srm"]:
        decision = (
            "Experiment anomaly: SRM detected. "
            "Prioritize debugging traffic splitting or data logging "
            "before interpreting experiment results."
        )
    elif primary_result["is_significant"] and primary_result["absolute_diff"] > 0 and not (
        guardrail_result["is_significant"] and guardrail_result["absolute_diff"] > 0
    ):
        decision = (
            "Recommend rollout: primary metric shows significant improvement "
            "and guardrail metrics are not degraded."
        )
    elif primary_result["is_significant"] and primary_result["absolute_diff"] < 0:
        decision = "Do not launch: primary metric shows significant decline."
    else:
        decision = (
            "Continue monitoring: primary metric is not yet statistically significant. "
            "Consider increasing sample size or extending experiment duration."
        )

    result = {
        "group_summary": {
            "control": _summarize_group(control),
            "treatment": _summarize_group(treatment),
        },
        "metric_results": metric_results,
        "srm": srm,
        "segment_results": segment_rows,
        "decision": decision,
        "sample_records_preview": records[:20],
    }

    if return_events:
        events = []
        for r in records:
            events.append({
                "experiment_id": experiment["experiment_id"],
                "user_id": r["user_id"],
                "group_name": r["group"],
                "gender": r["gender"],
                "device": r["device"],
                "active_level": r["active_level"],
                "is_new_user": r["is_new_user"],
                "clicked": r["clicked"],
                "ordered": r["ordered"],
                "duration": r["duration"],
                "leave_10s": bool(r["leave_10s"]),
                "revenue": r["revenue"],
            })
        return result, events

    return result
