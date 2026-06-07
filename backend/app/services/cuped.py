"""CUPED variance reduction for A/B experiment analysis.

CUPED (Controlled-experiment Using Pre-Experiment Data) reduces metric
variance by leveraging pre-experiment covariates correlated with the
outcome metric, increasing test sensitivity without requiring larger samples.
"""
import numpy as np
from typing import Any


def compute_cuped_adjustment(
    control_values: np.ndarray,
    treatment_values: np.ndarray,
    control_covariate: np.ndarray,
    treatment_covariate: np.ndarray,
) -> dict[str, Any]:
    """Apply CUPED adjustment to reduce variance using a pre-experiment covariate.

    Theta (theta) is estimated from pooled data as:
        theta = Cov(Y, X) / Var(X)
    Adjusted metric: Y_adj = Y - theta * (X - mean(X))

    Returns:
        Dict with original means, adjusted means, theta, and variance reduction ratio.
    """
    # Pool covariate to estimate global theta
    all_cov = np.concatenate([control_covariate, treatment_covariate])
    all_vals = np.concatenate([control_values, treatment_values])

    cov_var = np.var(all_cov, ddof=1)
    if cov_var < 1e-12:
        return {
            "method": "cuped",
            "theta": 0.0,
            "control_mean_original": float(np.mean(control_values)),
            "treatment_mean_original": float(np.mean(treatment_values)),
            "control_mean_adjusted": float(np.mean(control_values)),
            "treatment_mean_adjusted": float(np.mean(treatment_values)),
            "variance_reduction": 0.0,
        }

    theta = np.cov(all_vals, all_cov)[0, 1] / cov_var

    control_adjusted = control_values - theta * (control_covariate - np.mean(all_cov))
    treatment_adjusted = treatment_values - theta * (treatment_covariate - np.mean(all_cov))

    # Variance of the difference estimator (original vs adjusted)
    var_original = (np.var(control_values, ddof=1) / len(control_values) +
                    np.var(treatment_values, ddof=1) / len(treatment_values))
    var_adjusted = (np.var(control_adjusted, ddof=1) / len(control_adjusted) +
                    np.var(treatment_adjusted, ddof=1) / len(treatment_adjusted))

    var_reduction = 1 - var_adjusted / max(var_original, 1e-12)

    return {
        "method": "cuped",
        "theta": float(theta),
        "control_mean_original": float(np.mean(control_values)),
        "treatment_mean_original": float(np.mean(treatment_values)),
        "control_mean_adjusted": float(np.mean(control_adjusted)),
        "treatment_mean_adjusted": float(np.mean(treatment_adjusted)),
        "variance_reduction": round(float(var_reduction), 4),
    }


def generate_covariate(rng: np.random.Generator, size: int,
                       metric_values: np.ndarray,
                       correlation: float = 0.5) -> np.ndarray:
    """Generate a synthetic pre-experiment covariate correlated with metric values.

    Uses a linear model: covariate = rho * metric + sqrt(1-rho^2) * noise,
    ensuring Cov(covariate, metric) = rho * Var(metric).
    """
    noise = rng.normal(0, 1, size)
    covariate = correlation * metric_values + np.sqrt(1 - correlation**2) * noise
    return covariate
