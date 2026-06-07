"""Sample size estimation for A/B experiment design.

Provides three essential power analysis functions:
1. Estimate required sample size given MDE (minimum detectable effect).
2. Estimate MDE given available sample size.
3. Calculate achieved statistical power given sample size and MDE.

All functions use the standard two-sided proportion test formula.
"""
from math import sqrt
from scipy.stats import norm


def estimate_sample_size(
    baseline_rate: float,
    mde: float,
    alpha: float = 0.05,
    power: float = 0.80,
    ratio: float = 1.0,
) -> dict:
    """Estimate required sample size for a two-sided proportion test.

    Uses the standard formula:
        n = (z_alpha/2 * sqrt(p_bar*(1-p_bar)*(1+1/r)) +
             z_beta * sqrt(p1*(1-p1) + p2*(1-p2)/r))^2 / mde^2

    Args:
        baseline_rate: Baseline conversion rate (e.g., 0.10 for 10% CTR).
        mde: Minimum detectable effect in absolute terms (e.g., 0.01 = 1pp).
        alpha: Significance level (default 0.05).
        power: Desired statistical power (default 0.80).
        ratio: Treatment/control sample size ratio (default 1.0).

    Returns:
        Dict with required sample sizes and derived MDE values.
    """
    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)

    p1 = baseline_rate
    p2 = baseline_rate + mde
    p_bar = (p1 + ratio * p2) / (1 + ratio)

    numerator = (z_alpha * sqrt((1 + 1/ratio) * p_bar * (1 - p_bar)) +
                 z_beta * sqrt(p1*(1-p1) + p2*(1-p2)/ratio)) ** 2
    n_per_control = numerator / (mde ** 2)
    n_per_treatment = n_per_control * ratio
    total = n_per_control + n_per_treatment

    return {
        "baseline_rate": baseline_rate,
        "mde_absolute": mde,
        "mde_relative": mde / baseline_rate if baseline_rate else 0,
        "alpha": alpha,
        "power": power,
        "required_control": int(n_per_control) + 1,
        "required_treatment": int(n_per_treatment) + 1,
        "required_total": int(total) + 2,
    }


def estimate_mde(
    baseline_rate: float,
    sample_size: int,
    alpha: float = 0.05,
    power: float = 0.80,
    ratio: float = 1.0,
) -> dict:
    """Estimate minimum detectable effect given a fixed sample size.

    Inverts the sample size formula to solve for MDE. Useful for
    understanding what effect sizes are detectable with available traffic.

    Returns:
        Dict with absolute and relative MDE estimates.
    """
    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)

    n_control = sample_size / (1 + ratio)
    n_treatment = n_control * ratio

    def _mde_for_rate(p):
        return (z_alpha + z_beta) * sqrt(p * (1-p) * (1/n_control + 1/n_treatment))

    mde = _mde_for_rate(baseline_rate)

    return {
        "baseline_rate": baseline_rate,
        "sample_size": sample_size,
        "alpha": alpha,
        "power": power,
        "mde_absolute": round(mde, 6),
        "mde_relative": round(mde / baseline_rate, 4) if baseline_rate else 0,
        "per_group": int(n_control),
    }


def power_analysis(
    baseline_rate: float,
    sample_size: int,
    mde: float,
    alpha: float = 0.05,
    ratio: float = 1.0,
) -> dict:
    """Calculate achieved statistical power given sample size and MDE.

    Computes the probability of correctly rejecting H0 when the true
    effect equals mde. Helps answer: "Is my sample size sufficient?"

    Returns:
        Dict with achieved power and per-group sample sizes.
    """
    n_control = sample_size / (1 + ratio)
    n_treatment = n_control * ratio

    p1 = baseline_rate
    p2 = baseline_rate + mde
    p_bar = (p1 + ratio * p2) / (1 + ratio)
    se = sqrt(p_bar * (1-p_bar) * (1/n_control + 1/n_treatment))

    z_alpha = norm.ppf(1 - alpha / 2)
    z_power = (abs(mde) / max(se, 1e-12)) - z_alpha
    achieved_power = norm.cdf(z_power)

    return {
        "baseline_rate": baseline_rate,
        "sample_size": sample_size,
        "mde_absolute": mde,
        "alpha": alpha,
        "achieved_power": round(float(achieved_power), 4),
        "per_group": int(n_control),
    }
