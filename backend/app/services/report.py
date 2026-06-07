"""HTML experiment report generation.

Produces a complete, self-contained HTML report with core metrics table,
CUPED adjustment details, daily trend data, and segment analysis.
Includes responsive CSS styling with decision badges.
"""
from datetime import datetime
from typing import Any


def generate_html_report(experiment: dict[str, Any],
                         result: dict[str, Any],
                         cuped_result: dict | None = None,
                         correction_result: dict | None = None,
                         daily_trend: list[dict] | None = None) -> str:
    """Generate a complete HTML experiment report.

    Args:
        experiment: Experiment configuration dict.
        result: Simulation result from simulate_experiment().
        cuped_result: Optional CUPED variance reduction results.
        correction_result: Optional multiple-testing correction results.
        daily_trend: Optional daily cumulative trend data.

    Returns:
        Full HTML document string.
    """

    exp_name = experiment.get("name", "Unnamed")
    exp_id = experiment.get("experiment_id", "")
    created = experiment.get("created_at", "")

    def _fmt(v, d=4):
        if v is None:
            return "N/A"
        return f"{v:.{d}f}"

    def _pct(v):
        if v is None:
            return "N/A"
        return f"{v*100:.2f}%"

    # Build metric table rows
    metric_rows = ""
    for m in result.get("metric_results", []):
        sig = "Y" if m.get("is_significant") else "N"
        bonf_sig = ""
        bh_sig = ""
        if correction_result:
            for cm in correction_result.get("metric_results", []):
                if cm["metric_name"] == m["metric_name"]:
                    bonf_sig = "Y" if cm.get("bonferroni_significant") else "N"
                    bh_sig = "Y" if cm.get("bh_fdr_significant") else "N"
                    break
        bonf_col = f"<td>{bonf_sig}</td>" if bonf_sig else ""
        bh_col = f"<td>{bh_sig}</td>" if bh_sig else ""
        metric_rows += f"""<tr>
            <td><strong>{m['metric_name']}</strong></td>
            <td>{_fmt(m.get('control_value'))}</td>
            <td>{_fmt(m.get('treatment_value'))}</td>
            <td>{_fmt(m.get('absolute_diff'))}</td>
            <td>{_pct(m.get('relative_lift'))}</td>
            <td>{_fmt(m.get('p_value'), 6)}</td>
            <td>[{_fmt(m.get('ci_lower'))}, {_fmt(m.get('ci_upper'))}]</td>
            <td>{sig}</td>
            {bonf_col}{bh_col}
        </tr>"""

    extra_cols = ""
    if correction_result:
        extra_cols = "<th>Bonferroni</th><th>BH-FDR</th>"

    # CUPED section
    cuped_section = ""
    if cuped_result:
        cuped_section = f"""<h2>CUPED Variance Reduction</h2>
        <table>
        <tr>
            <th>Metric</th>
            <th>Theta</th>
            <th>Control (orig)</th>
            <th>Treatment (orig)</th>
            <th>Control (adj)</th>
            <th>Treatment (adj)</th>
            <th>Var Reduction</th>
        </tr>
        <tr>
            <td>-</td>
            <td>{_fmt(cuped_result.get('theta'))}</td>
            <td>{_fmt(cuped_result.get('control_mean_original'))}</td>
            <td>{_fmt(cuped_result.get('treatment_mean_original'))}</td>
            <td>{_fmt(cuped_result.get('control_mean_adjusted'))}</td>
            <td>{_fmt(cuped_result.get('treatment_mean_adjusted'))}</td>
            <td>{_pct(cuped_result.get('variance_reduction'))}</td>
        </tr>
        </table>"""

    # Daily trend section
    daily_section = ""
    if daily_trend:
        daily_rows = ""
        for d in daily_trend:
            daily_rows += (
                f"<tr>"
                f"<td>Day {d.get('day')}</td>"
                f"<td>{d.get('control_users', 0)}</td>"
                f"<td>{d.get('treatment_users', 0)}</td>"
                f"<td>{_pct(d.get('control_ctr', 0))}</td>"
                f"<td>{_pct(d.get('treatment_ctr', 0))}</td>"
                f"</tr>"
            )
        daily_section = f"""<h2>Daily Trend</h2>
        <table>
        <tr><th>Day</th><th>Control Users</th><th>Treatment Users</th><th>Control CTR</th><th>Treatment CTR</th></tr>
        {daily_rows}</table>"""

    srm = result.get("srm", {})
    gs = result.get("group_summary", {})
    decision_text = result.get("decision", "N/A")

    # Determine decision CSS class
    if "rollout" in str(decision_text).lower() or "recommend" in str(decision_text).lower():
        decision_css = "positive"
    elif "not launch" in str(decision_text).lower() or "decline" in str(decision_text).lower():
        decision_css = "negative"
    else:
        decision_css = "neutral"

    srm_status = "WARNING: Anomaly detected" if srm.get("has_srm") else "OK: Passed"
    srm_color = "#dc2626" if srm.get("has_srm") else "#16a34a"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{exp_name} - AB Experiment Report</title>
<style>
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    max-width: 960px; margin: 0 auto; padding: 40px 20px;
    color: #1f2937; background: #f9fafb;
}}
h1 {{ color: #0284c7; border-bottom: 3px solid #0284c7; padding-bottom: 12px; }}
h2 {{ color: #374151; margin-top: 32px; }}
.meta {{ color: #6b7280; font-size: 14px; }}
table {{
    width: 100%; border-collapse: collapse; margin: 16px 0;
    background: white; border-radius: 10px; overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}}
th {{ background: #f3f4f6; padding: 10px 14px; text-align: left; font-size: 13px; color: #6b7280; }}
td {{ padding: 10px 14px; border-top: 1px solid #e5e7eb; font-size: 13px; }}
.decision {{
    padding: 16px 20px; border-radius: 10px; font-weight: 700; margin: 16px 0;
}}
.decision.positive {{ background: #dcfce7; color: #15803d; }}
.decision.negative {{ background: #fef2f2; color: #b91c1c; }}
.decision.neutral {{ background: #f0f9ff; color: #0369a1; }}
.summary {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
.summary-box {{
    background: white; padding: 16px 20px; border-radius: 10px;
    border: 1px solid #e5e7eb;
}}
.summary-box strong {{ font-size: 24px; color: #1f2937; }}
footer {{
    margin-top: 40px; padding-top: 16px; border-top: 1px solid #e5e7eb;
    color: #9ca3af; font-size: 12px;
}}
</style>
</head>
<body>
<h1>{exp_name}</h1>
<p class="meta">{exp_id} &middot; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
 &middot; Created: {created[:10] if created else 'N/A'}</p>

<div class="decision {decision_css}">{decision_text}</div>

<div class="summary">
  <div class="summary-box">
    <span>Control Group</span>
    <strong>{gs.get('control',{}).get('users','?')}</strong>
    <p>CTR {_pct(gs.get('control',{}).get('ctr'))}
    &middot; CVR {_pct(gs.get('control',{}).get('cvr'))}
    &middot; ARPU ${_fmt(gs.get('control',{}).get('arpu'), 2)}</p>
  </div>
  <div class="summary-box">
    <span>Treatment Group</span>
    <strong>{gs.get('treatment',{}).get('users','?')}</strong>
    <p>CTR {_pct(gs.get('treatment',{}).get('ctr'))}
    &middot; CVR {_pct(gs.get('treatment',{}).get('cvr'))}
    &middot; ARPU ${_fmt(gs.get('treatment',{}).get('arpu'), 2)}</p>
  </div>
</div>

<p>SRM: p-value = {_fmt(srm.get('p_value'), 6)}
 &mdash; <span style="color:{srm_color}; font-weight:600;">{srm_status}</span></p>

<h2>Core Metrics</h2>
<table>
<tr>
    <th>Metric</th><th>Control</th><th>Treatment</th>
    <th>Delta Abs</th><th>Delta Rel</th>
    <th>p-value</th><th>CI (95%)</th><th>Significant</th>{extra_cols}
</tr>
{metric_rows}
</table>

{cuped_section}
{daily_section}

<h2>Segment Analysis</h2>
<table>
<tr>
    <th>Dimension</th><th>Segment</th>
    <th>Control N</th><th>Treatment N</th>
    <th>Control</th><th>Treatment</th>
    <th>Delta Rel</th><th>p-value</th>
</tr>"""

    for seg in result.get("segment_results", []):
        html += (
            f"<tr>"
            f"<td>{seg.get('segment_key','')}</td>"
            f"<td>{seg.get('segment_value','')}</td>"
            f"<td>{seg.get('control_users',0)}</td>"
            f"<td>{seg.get('treatment_users',0)}</td>"
            f"<td>{_fmt(seg.get('control_value'))}</td>"
            f"<td>{_fmt(seg.get('treatment_value'))}</td>"
            f"<td>{_pct(seg.get('relative_lift'))}</td>"
            f"<td>{_fmt(seg.get('p_value'), 6)}</td>"
            f"</tr>"
        )

    html += """</table>
<footer>Generated by ABTestLab Platform</footer>
</body></html>"""
    return html
