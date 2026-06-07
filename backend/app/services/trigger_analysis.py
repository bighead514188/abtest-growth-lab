"""Trigger analysis service for identifying metric drivers.

Analyzes experiment results to find key drivers of metric changes:
- Which metrics showed significant movement?
- Which user segments drove the primary metric change?
- Are there SRM anomalies or guardrail metric impacts?
"""
from typing import Any


def analyze_triggers(experiment: dict[str, Any],
                      result: dict[str, Any]) -> list[dict[str, Any]]:
    """Analyze experiment results to find key drivers of metric changes.

    Examines four categories:
    1. Which metrics achieved statistical significance.
    2. Which user segments drove the primary metric change.
    3. Whether SRM (Sample Ratio Mismatch) was detected.
    4. Whether guardrail metrics were impacted.

    Returns:
        List of trigger items sorted by impact (descending), each with
        analysis_type, metric/segment details, and impact score.
    """
    triggers = []
    primary = experiment.get("primary_metric", "ctr")

    # 1. Significant metric triggers
    metric_results = result.get("metric_results", [])
    for mr in metric_results:
        if mr.get("is_significant"):
            triggers.append({
                "analysis_type": "metric_significant",
                "metric_name": mr["metric_name"],
                "segment_key": None,
                "segment_value": None,
                "impact": round(abs(mr.get("relative_lift", 0)), 4),
                "detail": {
                    "relative_lift": mr.get("relative_lift"),
                    "absolute_diff": mr.get("absolute_diff"),
                    "p_value": mr.get("p_value"),
                    "direction": "up" if mr.get("absolute_diff", 0) > 0 else "down",
                },
            })

    # 2. Segment-level drivers for primary metric
    segment_results = result.get("segment_results", [])
    for sr in segment_results:
        if sr.get("is_significant") and sr.get("metric_name") == primary:
            triggers.append({
                "analysis_type": "segment_driver",
                "metric_name": sr["metric_name"],
                "segment_key": sr.get("segment_key"),
                "segment_value": sr.get("segment_value"),
                "impact": round(abs(sr.get("relative_lift", 0)), 4),
                "detail": {
                    "relative_lift": sr.get("relative_lift"),
                    "absolute_diff": sr.get("absolute_diff"),
                    "p_value": sr.get("p_value"),
                    "control_users": sr.get("control_users"),
                    "treatment_users": sr.get("treatment_users"),
                },
            })

    # 3. SRM anomaly check
    srm = result.get("srm", {})
    if srm.get("has_srm"):
        triggers.append({
            "analysis_type": "srm_anomaly",
            "metric_name": None,
            "segment_key": None,
            "segment_value": None,
            "impact": 1.0,  # Highest priority
            "detail": {
                "p_value": srm.get("p_value"),
                "control_count": srm.get("control_count"),
                "treatment_count": srm.get("treatment_count"),
                "expected_control": srm.get("expected_control"),
                "expected_treatment": srm.get("expected_treatment"),
            },
        })

    # 4. Guardrail metric impact
    guardrail = experiment.get("guardrail_metric")
    for mr in metric_results:
        if mr["metric_name"] == guardrail and mr.get("is_significant"):
            # Determine direction: for leave_10s_rate, higher is worse
            direction = "degraded" if mr.get("absolute_diff", 0) > 0 else "improved"
            if guardrail in ("leave_10s_rate",):
                direction = "degraded" if mr.get("absolute_diff", 0) > 0 else "improved"
            triggers.append({
                "analysis_type": "guardrail_impact",
                "metric_name": guardrail,
                "segment_key": None,
                "segment_value": None,
                "impact": round(abs(mr.get("relative_lift", 0)), 4),
                "detail": {
                    "direction": direction,
                    "relative_lift": mr.get("relative_lift"),
                    "p_value": mr.get("p_value"),
                },
            })

    # Sort by impact descending and assign ranks
    triggers.sort(key=lambda x: x["impact"], reverse=True)
    for i, t in enumerate(triggers):
        t["rank"] = i + 1

    return triggers
