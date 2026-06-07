"""Statistical hypothesis testing for A/B experiment analysis.

Provides:
- Two-proportion Z-test for ratio metrics (CTR, CVR, etc.)
- Welch''s T-test for continuous metrics (duration, ARPU)
- SRM (Sample Ratio Mismatch) detection via chi-square goodness-of-fit
"""
from math import sqrt
from typing import Any

import numpy as np
from scipy.stats import chi2_contingency, chisquare, norm, t


def _safe_div(a: float, b: float) -> float:
    """Division with zero-guard (returns 0.0 on zero denominator)."""
    return float(a / b) if b else 0.0


def two_proportion_test(x_control: int, n_control: int,
                        x_treatment: int, n_treatment: int) -> dict[str, Any]:
    """Two-sample proportion Z-test for binary metrics.

    Tests H0: p_control = p_treatment.
    Uses pooled standard error for the test statistic and unpooled for the CI.

    Returns dict with: method, statistic (z-score), p_value, ci_lower, ci_upper.
    """
    p_control = _safe_div(x_control, n_control)
    p_treatment = _safe_div(x_treatment, n_treatment)

    # Pooled SE for test statistic
    pooled = _safe_div(x_control + x_treatment, n_control + n_treatment)
    se_pooled = sqrt(max(pooled * (1 - pooled) * (1 / n_control + 1 / n_treatment), 1e-12))
    z = (p_treatment - p_control) / se_pooled
    p_value = 2 * (1 - norm.cdf(abs(z)))

    # Unpooled SE for confidence interval
    se_unpooled = sqrt(
        max(
            p_control * (1 - p_control) / n_control
            + p_treatment * (1 - p_treatment) / n_treatment,
            1e-12,
        )
    )
    diff = p_treatment - p_control
    ci_lower = diff - 1.96 * se_unpooled   # 95% CI (1.96 = z_0.025)
    ci_upper = diff + 1.96 * se_unpooled

    return {
        "method": "two_proportion_z_test",
        "statistic": float(z),
        "p_value": float(p_value),
        "ci_lower": float(ci_lower),
        "ci_upper": float(ci_upper),
    }


def welch_t_test(control_values: np.ndarray,
                 treatment_values: np.ndarray) -> dict[str, Any]:
    """Welch''s T-test for continuous metrics (unequal variances, unequal sizes).

    Does NOT assume equal variance between groups. Uses Satterthwaite
    approximation for degrees of freedom.

    Returns dict with: method, statistic (t), p_value, ci_lower, ci_upper.
    """
    x = np.asarray(control_values, dtype=float)
    y = np.asarray(treatment_values, dtype=float)
    n1, n2 = len(x), len(y)
    mean1, mean2 = float(np.mean(x)), float(np.mean(y))
    var1, var2 = float(np.var(x, ddof=1)), float(np.var(y, ddof=1))

    se = sqrt(max(var1 / n1 + var2 / n2, 1e-12))
    t_stat = (mean2 - mean1) / se

    # Satterthwaite degrees of freedom
    numerator = (var1 / n1 + var2 / n2) ** 2
    denominator = (var1 ** 2) / ((n1 ** 2) * (n1 - 1)) + (var2 ** 2) / ((n2 ** 2) * (n2 - 1))
    df = numerator / max(denominator, 1e-12)

    p_value = 2 * (1 - t.cdf(abs(t_stat), df=df))
    critical = t.ppf(0.975, df=df)
    diff = mean2 - mean1

    return {
        "method": "welch_t_test",
        "statistic": float(t_stat),
        "p_value": float(p_value),
        "ci_lower": float(diff - critical * se),
        "ci_upper": float(diff + critical * se),
    }


def srm_check(control_count: int, treatment_count: int,
              control_ratio: float, treatment_ratio: float) -> dict[str, Any]:
    """Sample Ratio Mismatch (SRM) detection via chi-square goodness-of-fit.

    Flags experiments where observed group sizes deviate significantly from
    expected ratios (p < 0.001), indicating potential data quality or
    assignment bugs.
    """
    total = control_count + treatment_count
    expected = [total * control_ratio, total * treatment_ratio]
    observed = [control_count, treatment_count]
    chi_stat, p_value = chisquare(observed, expected)

    return {
        "method": "chi_square_goodness_of_fit",
        "control_count": int(control_count),
        "treatment_count": int(treatment_count),
        "expected_control": float(expected[0]),
        "expected_treatment": float(expected[1]),
        "p_value": float(p_value),
        "has_srm": bool(p_value < 0.001),
    }
