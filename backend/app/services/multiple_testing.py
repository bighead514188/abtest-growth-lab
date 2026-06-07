"""Multiple testing correction for A/B experiment analysis.

When testing multiple metrics simultaneously, the probability of false
positives increases. This module provides:

- Bonferroni correction: controls family-wise error rate (FWER).
- Benjamini-Hochberg (BH) procedure: controls false discovery rate (FDR).
- Convenience wrapper to apply both to experiment metric results.
"""
import numpy as np
from typing import Any


def bonferroni_correction(p_values: list[float], alpha: float = 0.05) -> dict[str, Any]:
    """Apply Bonferroni correction for multiple comparisons.

    Divides alpha by the number of tests, ensuring FWER <= alpha.
    Conservative but simple.

    Returns:
        Dict with adjusted threshold and per-test significance flags.
    """
    n = len(p_values)
    adjusted_alpha = alpha / n
    results = []
    for i, p in enumerate(p_values):
        results.append({
            "index": i,
            "p_value": p,
            "adjusted_threshold": adjusted_alpha,
            "is_significant": bool(p < adjusted_alpha),
        })
    return {
        "method": "bonferroni",
        "n_tests": n,
        "original_alpha": alpha,
        "adjusted_alpha": adjusted_alpha,
        "results": results,
    }


def bh_fdr_correction(p_values: list[float], alpha: float = 0.05) -> dict[str, Any]:
    """Apply Benjamini-Hochberg FDR correction.

    Controls the expected proportion of false positives among all
    rejected hypotheses. More powerful than Bonferroni when many
    tests are truly non-null.

    Algorithm:
    1. Sort p-values in ascending order.
    2. Find largest k where p(k) <= alpha * k / n.
    3. Reject all hypotheses with rank <= k.
    """
    n = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])

    # Find the largest rank where p-value passes the BH threshold
    max_sig_rank = 0
    for rank, (_, p_val) in enumerate(indexed, 1):
        if p_val <= alpha * rank / n:
            max_sig_rank = rank

    results = []
    for orig_idx, p_val in enumerate(p_values):
        # Determine the rank of this p-value
        rank = next(r for r, (idx, _) in enumerate(indexed, 1) if idx == orig_idx)
        results.append({
            "index": orig_idx,
            "p_value": p_val,
            "rank": rank,
            "bh_threshold": round(alpha * rank / n, 6),
            "is_significant": rank <= max_sig_rank,
        })

    return {
        "method": "bh_fdr",
        "n_tests": n,
        "original_alpha": alpha,
        "results": results,
    }


def apply_corrections(metric_results: list[dict],
                       alpha: float = 0.05) -> dict[str, Any]:
    """Apply both Bonferroni and BH corrections to experiment metric results.

    Modifies metric_results in-place by adding 'bonferroni_significant' and
    'bh_fdr_significant' boolean flags to each metric dict.

    Returns:
        Dict with full Bonferroni and BH correction details plus updated metrics.
    """
    p_values = [m["p_value"] for m in metric_results]

    bonf = bonferroni_correction(p_values, alpha)
    bh = bh_fdr_correction(p_values, alpha)

    # Attach corrected significance flags to each metric
    for i, m in enumerate(metric_results):
        m["bonferroni_significant"] = bonf["results"][i]["is_significant"]
        m["bh_fdr_significant"] = bh["results"][i]["is_significant"]

    return {
        "bonferroni": bonf,
        "bh_fdr": bh,
        "metric_results": metric_results,
    }
