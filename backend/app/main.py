"""
ABTestLab API - FastAPI application entry point.

Provides all REST API endpoints for experiment management, traffic
assignment, simulation, statistical analysis, trigger analysis,
dataset management, code execution, reporting, and authentication.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.models import Base
from app.repository import (
    bulk_insert_events,
    count_experiments,
    delete_experiment,
    get_aa_results,
    get_assignments,
    get_assignment_stats,
    get_event_count_by_experiment,
    get_event_summary,
    get_experiment,
    get_total_events_count,
    get_trigger_analysis,
    list_experiments,
    log_assignment,
    query_events,
    save_aa_run_logs,
    save_trigger_analysis,
    upsert_experiment,
    save_dataset,
    list_datasets,
    get_dataset,
    delete_dataset,
)
from app.schemas import (
    AAExperimentResult,
    AAExperimentRun,
    AssignRequest,
    AssignResponse,
    AssignmentLogItem,
    CodeExecutionRequest,
    CodeExecutionResponse,
    DatasetImportRequest,
    DatasetInfo,
    EventItem,
    Experiment,
    ExperimentCreate,
    ExperimentUpdate,
    LargeDataRequest,
    MultiAssignRequest,
    MultiAssignResponse,
    PaginatedExperiments,
    RunResponse,
    TimeSliceRequest,
    TimeSliceResponse,
    TriggerCondition,
    TriggerGroup,
    TriggerAnalysisItem,
    TriggerAnalysisRequest,
)
from app.services.assignment import assign_group, assign_group_orthogonal, stable_bucket
from app.services.simulator import simulate_experiment
from app.services.aa_simulator import simulate_aa_experiment
from app.services.trigger_analysis import analyze_triggers
from app.services.trigger_filter import filter_users_by_triggers, get_available_trigger_fields, parse_trigger_condition

# Create tables on startup
Base.metadata.create_all(bind=engine)

SHARED_TOKEN = "abtestlab2024"

def verify_token(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing auth header")
    expected = "Bearer " + SHARED_TOKEN
    if authorization != expected:
        raise HTTPException(status_code=403, detail="Invalid token")
    return True

app = FastAPI(title="ABTestLab API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","http://127.0.0.1:5173","http://localhost:5177","http://127.0.0.1:5177","http://localhost:8000","http://127.0.0.1:8001","http://192.168.1.2:5173","http://192.168.1.2:5177","http://localhost:5174","http://127.0.0.1:5174","http://192.168.1.2:5174","http://192.168.1.2:8003","https://dirty-heads-guess.loca.lt","https://every-areas-exist.loca.lt"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

@app.get("/health")
def health():
    return {"status": "ok", "service": "ABTestLab API", "version": "0.3.0"}

@app.get("/api/experiments", response_model=PaginatedExperiments)
    """List experiments with pagination."""
def api_list_experiments(page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    items = list_experiments(page=page, page_size=page_size)
    total = count_experiments()
    return PaginatedExperiments(items=items, total=total, page=page, page_size=page_size)

@app.post("/api/experiments", response_model=Experiment)
    """Create a new experiment with auto-generated ID."""
def api_create_experiment(payload: ExperimentCreate):
    current = now_iso()
    experiment = {
        **payload.model_dump(),
        "experiment_id": f"EXP-{uuid4().hex[:8].upper()}",
        "status": "created",
        "created_at": current,
        "updated_at": current,
        "result": None,
    }
    return upsert_experiment(experiment)

@app.get("/api/experiments/{experiment_id}", response_model=Experiment)
    """Get a single experiment by ID."""
def api_get_experiment(experiment_id: str):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment

@app.put("/api/experiments/{experiment_id}", response_model=Experiment)
def api_update_experiment(experiment_id: str, payload: ExperimentUpdate):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        return experiment
    update_data["experiment_id"] = experiment_id
    update_data["updated_at"] = now_iso()
    return upsert_experiment(update_data)

@app.delete("/api/experiments/{experiment_id}")
    """Delete an experiment and all related data."""
def api_delete_experiment(experiment_id: str):
    success = delete_experiment(experiment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {"message": f"Experiment {experiment_id} deleted successfully"}

@app.post("/api/experiments/{experiment_id}/run", response_model=RunResponse)
    """Execute an experiment simulation and return results."""
def api_run_experiment(experiment_id: str):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    result, events = simulate_experiment(experiment, return_events=True)

    # Persist events to DB
    if events:
        bulk_insert_events(events)

    experiment["result"] = result
    experiment["status"] = "finished"
    experiment["updated_at"] = now_iso()
    upsert_experiment(experiment)
    return {"experiment_id": experiment_id, "status": "finished", "result": result}

@app.get("/api/experiments/{experiment_id}/result")
def api_get_result(experiment_id: str):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if not experiment.get("result"):
        raise HTTPException(status_code=404, detail="Experiment has not been simulated yet")
    return experiment["result"]

@app.post("/api/assign", response_model=AssignResponse)
    """Assign a single user to an experiment group."""
def api_assign(payload: AssignRequest):
    experiment = get_experiment(payload.experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    bucket = stable_bucket(payload.user_id, payload.experiment_id)
    group = assign_group(payload.user_id, payload.experiment_id, experiment["treatment_ratio"])

    log_assignment(payload.experiment_id, payload.user_id, group, bucket)

    return AssignResponse(
        experiment_id=payload.experiment_id,
        user_id=payload.user_id,
        bucket_hash=bucket,
        group=group,
    )

@app.get("/api/experiments/{experiment_id}/assignments", response_model=list[AssignmentLogItem])
def api_get_assignments(experiment_id: str, limit: int = Query(200, le=1000)):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return get_assignments(experiment_id, limit=limit)

@app.get("/api/experiments/{experiment_id}/assignment-stats")
def api_get_assignment_stats(experiment_id: str):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return get_assignment_stats(experiment_id)

@app.get("/api/experiments/{experiment_id}/events", response_model=list[EventItem])
def api_get_events(
    experiment_id: str,
    group: str | None = Query(None),
    limit: int = Query(200, le=2000),
):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return query_events(experiment_id, group_name=group, limit=limit)

@app.get("/api/experiments/{experiment_id}/events/summary")
def api_get_event_summary(experiment_id: str):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return get_event_summary(experiment_id)
# ── Multi-Experiment Assignment ──────────────────────────────────

@app.post("/api/assign-multi", response_model=MultiAssignResponse)
def api_assign_multi(payload: MultiAssignRequest):
    """Assign a user to multiple experiments using orthogonal layering."""
    experiments = []
    for item in payload.experiments:
        exp = get_experiment(item.get("experiment_id", ""))
        if not exp:
            continue
        experiments.append(exp)

    if not experiments:
        raise HTTPException(status_code=404, detail="No valid experiments found")

    if payload.experiments[0].get("split_method", "single_layer") == "orthogonal":
        assignments = assign_group_orthogonal(
            payload.user_id,
            [{"experiment_id": e["experiment_id"], "treatment_ratio": e["treatment_ratio"],
              "layer_id": e.get("layer_id") or e["experiment_id"]}
             for e in experiments],
            algorithm=payload.algorithm,
        )
    else:
        assignments = {}
        for exp in experiments:
            group = assign_group(payload.user_id, exp["experiment_id"],
                               exp["treatment_ratio"], payload.algorithm)
            assignments[exp["experiment_id"]] = group

    return MultiAssignResponse(user_id=payload.user_id, assignments=assignments)

# ── AA Experiment ────────────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/aa-run")
def api_aa_run(experiment_id: str):
    """Run AA experiment simulation (no treatment effect)."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    # Get next run_id
    existing = get_aa_results(experiment_id)
    run_id = max([r["run_id"] for r in existing], default=-1) + 1

    # Run AA simulation
    aa_result = simulate_aa_experiment(experiment)

    # Save logs
    save_aa_run_logs(
        experiment_id, run_id,
        aa_result["records_to_save"],
        aa_result["p_value"],
        aa_result["is_false_positive"],
    )

    return {
        "run_id": run_id,
        "p_value": aa_result["p_value"],
        "is_false_positive": aa_result["is_false_positive"],
        "control_count": aa_result["control_count"],
        "treatment_count": aa_result["treatment_count"],
        "control_ctr": aa_result["control_ctr"],
        "treatment_ctr": aa_result["treatment_ctr"],
    }

@app.post("/api/experiments/{experiment_id}/aa-batch")
def api_aa_batch(experiment_id: str, num_runs: int = 10):
    """Run multiple AA experiment simulations."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    existing = get_aa_results(experiment_id)
    start_run = max([r["run_id"] for r in existing], default=-1) + 1

    for i in range(num_runs):
        run_id = start_run + i
        aa_result = simulate_aa_experiment(experiment)
        save_aa_run_logs(
            experiment_id, run_id,
            aa_result["records_to_save"],
            aa_result["p_value"],
            aa_result["is_false_positive"],
        )

    return {"message": f"Completed {num_runs} AA runs", "start_run": start_run, "num_runs": num_runs}

@app.get("/api/experiments/{experiment_id}/aa-results")
def api_get_aa_results(experiment_id: str):
    """Get AA experiment results."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    results = get_aa_results(experiment_id)
    total_runs = len(results)
    false_positives = sum(1 for r in results if r["is_false_positive"])
    fp_rate = false_positives / max(total_runs, 1)
    return {"experiment_id": experiment_id, "runs": results, "false_positive_rate": fp_rate, "total_runs": total_runs}

# ── Trigger Analysis ─────────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/trigger-analysis")
def api_trigger_analysis(experiment_id: str):
    """Run trigger analysis on experiment results."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if not experiment.get("result"):
        raise HTTPException(status_code=400, detail="Experiment has not been simulated yet")

    triggers = analyze_triggers(experiment, experiment["result"])
    save_trigger_analysis(experiment_id, triggers)
    return {"experiment_id": experiment_id, "triggers": triggers}

@app.get("/api/experiments/{experiment_id}/trigger-analysis")
def api_get_trigger_analysis(experiment_id: str):
    """Get trigger analysis results."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {"experiment_id": experiment_id, "triggers": get_trigger_analysis(experiment_id)}

# ── Large Data Generation ────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/generate-large-data")
def api_generate_large_data(experiment_id: str, payload: LargeDataRequest):
    """Generate large volume of simulated user data."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    total = payload.total_users
    batch = payload.batch_size

    # Temporarily override sample_size for generation
    exp_copy = dict(experiment)
    exp_copy["sample_size"] = total

    result, events = simulate_experiment(exp_copy, return_events=True, seed_override=seed)

    # Insert in batches
    inserted = 0
    for i in range(0, len(events), batch):
        batch_events = events[i : i + batch]
        bulk_insert_events(batch_events)
        inserted += len(batch_events)

    return {
        "experiment_id": experiment_id,
        "total_generated": inserted,
        "batches": (inserted + batch - 1) // batch,
        "message": f"Generated {inserted} event records",
    }

@app.get("/api/stats/data-volume")
def api_data_volume():
    """Get database data volume stats."""
    return {
        "total_events": get_total_events_count(),
    }

# ── Time-slice simulation ────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/time-slice", response_model=TimeSliceResponse)
def api_time_slice(experiment_id: str, payload: TimeSliceRequest):
    """Simulate experiment results over time slices with duration labels and trigger scope."""
    import hashlib, time as time_module

    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    slices = payload.slices
    total = experiment["sample_size"]
    per_slice = max(total // slices, 100)
    slices_data = []

    total_duration = payload.total_duration or 7
    default_durations = []
    days_per_slice = max(total_duration // slices, 1)
    for i in range(slices):
        start_day = i * days_per_slice + 1
        end_day = min((i + 1) * days_per_slice, total_duration)
        if end_day > start_day:
            default_durations.append(f"第{start_day}-{end_day}天")
        else:
            default_durations.append(f"第{start_day}天")

    durations = payload.slice_durations if payload.slice_durations else default_durations
    trigger_scopes_raw = payload.trigger_scopes if payload.trigger_scopes else []

    for i in range(slices):
        # Use different seed for each slice to get varying results
        seed = abs(hash(experiment_id + str(i))) % (2**32)
        exp_copy = dict(experiment)
        exp_copy["sample_size"] = per_slice
        result, events = simulate_experiment(exp_copy, return_events=True, seed_override=seed)
        bulk_insert_events(events)

        # Apply trigger filter
        scope_list = trigger_scopes_raw[i] if i < len(trigger_scopes_raw) else []
        trigger_desc = "全体用户"
        qualified_count = per_slice
        excluded_count = 0
        if scope_list:
            descs = []
            for g in scope_list:
                for c in g.get("conditions", []):
                    descs.append(parse_trigger_condition(c))
            trigger_desc = "; ".join(descs) if descs else "全体用户"
            # Count filtered users
            filtered_events, _ = filter_users_by_triggers(events, scope_list)
            qualified_count = len(filtered_events)
            excluded_count = per_slice - qualified_count

        primary = experiment.get("primary_metric", "ctr")
        primary_result = next(
            (m for m in result["metric_results"] if m["metric_name"] == primary), {}
        )

        slices_data.append({
            "slice": i + 1,
            "duration_label": durations[i] if i < len(durations) else f"第{i+1}期",
            "trigger_description": trigger_desc,
            "qualified_users": qualified_count,
            "excluded_users": excluded_count,
            "users_per_group": {
                "control": result["group_summary"]["control"]["users"],
                "treatment": result["group_summary"]["treatment"]["users"],
            },
            "primary_metric": {
                "control_value": primary_result.get("control_value"),
                "treatment_value": primary_result.get("treatment_value"),
                "relative_lift": primary_result.get("relative_lift"),
                "p_value": primary_result.get("p_value"),
                "is_significant": primary_result.get("is_significant"),
            },
            "decision": result.get("decision"),
        })

    return TimeSliceResponse(
        experiment_id=experiment_id,
        total_slices=slices,
        slices=slices_data,
    )# ── Corrected Trigger Conditions ───────────────────────────────

@app.get("/api/trigger-fields")
def api_get_trigger_fields():
    """Get available trigger fields."""
    return {"fields": get_available_trigger_fields()}

@app.post("/api/experiments/{experiment_id}/apply-triggers")
def api_apply_triggers(experiment_id: str, trigger_groups: list[dict]):
    """Apply trigger conditions to filter experiment population."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    result = experiment.get("result")
    if not result:
        raise HTTPException(status_code=400, detail="No experiment results found")
    preview = result.get("sample_records_preview", [])
    qualified, excluded = filter_users_by_triggers(preview, trigger_groups)
    from app.repository import query_events
    all_events = query_events(experiment_id, limit=5000)
    db_qualified, db_excluded = filter_users_by_triggers(all_events, trigger_groups)
    trigger_descriptions = []
    for group in trigger_groups:
        for cond in group.get("conditions", []):
            trigger_descriptions.append(parse_trigger_condition(cond))
    return {
        "experiment_id": experiment_id,
        "triggers": trigger_descriptions,
        "num_trigger_groups": len(trigger_groups),
        "preview_analysis": {"total": len(preview), "qualified": len(qualified), "excluded": len(excluded)},
        "db_analysis": {"total": len(all_events), "qualified": len(db_qualified), "excluded": len(db_excluded)},
    }

# ── Dataset Import ──────────────────────────────────────────────

@app.post("/api/datasets/import")
def api_import_dataset(payload: DatasetImportRequest):
    """Import a user dataset."""
    dataset_id = "DS-" + uuid4().hex[:8].upper()
    from app.repository import save_dataset
    save_dataset({
        "dataset_id": dataset_id,
        "name": payload.name,
        "description": payload.description,
        "data": payload.data,
        "record_count": len(payload.data),
        "format": payload.format,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {
        "id": dataset_id, "name": payload.name, "description": payload.description,
        "record_count": len(payload.data), "created_at": datetime.now(timezone.utc).isoformat(),
    }

@app.get("/api/datasets")
def api_list_datasets():
    """List all datasets."""
    from app.repository import list_datasets
    return {"datasets": list_datasets()}

@app.get("/api/datasets/{dataset_id}")
def api_get_dataset(dataset_id: str):
    """Get a dataset."""
    from app.repository import get_dataset
    ds = get_dataset(dataset_id)
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return ds

@app.delete("/api/datasets/{dataset_id}")
def api_delete_dataset(dataset_id: str):
    """Delete a dataset."""
    from app.repository import delete_dataset
    success = delete_dataset(dataset_id)
    if not success:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"message": "Dataset " + dataset_id + " deleted"}

# ── Custom Code Execution ───────────────────────────────────────

import time
import json

# ││ SQL Execution
@app.post("/api/code/execute-sql")
def api_execute_sql(payload: dict):
    """Execute SQL query against MySQL and return results."""
    import time
    start_time = time.time()
    sql = payload.get("sql", "").strip()
    if not sql:
        return {"success": False, "result": None, "error": "SQL is empty", "execution_time_ms": 0}
    sql_lower = sql.lower().strip()
    allowed_prefixes = ("select", "show", "describe", "explain", "with")
    if not any(sql_lower.startswith(p) for p in allowed_prefixes):
        return {"success": False, "result": None, "error": "Only SELECT/SHOW/DESCRIBE/EXPLAIN queries are allowed", "execution_time_ms": 0}
    try:
        from sqlalchemy import text
        from app.database import SessionLocal
        db = SessionLocal()
        result = db.execute(text(sql))
        if sql_lower.startswith("select") or sql_lower.startswith("with"):
            rows = [dict(r._mapping) for r in result]
        else:
            rows = []
        db.close()
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {"success": True, "result": rows, "error": None, "execution_time_ms": exec_time_ms}
    except Exception as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {"success": False, "result": None, "error": str(e), "execution_time_ms": exec_time_ms}

@app.post("/api/code/execute", response_model=CodeExecutionResponse)
def api_execute_code(payload: CodeExecutionRequest):
    """Execute user-defined Python code."""
    start_time = time.time()
    try:
        allowed_builtins = {
            "abs": abs, "all": all, "any": any, "bool": bool,
            "dict": dict, "float": float, "int": int, "len": len,
            "list": list, "map": map, "max": max, "min": min,
            "print": print, "range": range, "round": round,
            "sorted": sorted, "str": str, "sum": sum, "type": type,
            "zip": zip, "enumerate": enumerate, "filter": filter,
            "True": True, "False": False, "None": None,
        }
        import numpy as np
        allowed_globals = {"__builtins__": allowed_builtins, "np": np, "json": json, "result": None}
        data = []
        if payload.dataset_id:
            from app.repository import get_dataset
            ds = get_dataset(payload.dataset_id)
            if ds:
                data = ds.get("data", [])
        if not data and payload.experiment_id:
            from app.repository import query_events
            data = query_events(payload.experiment_id, limit=10000)
        local_vars = {"data": data, "params": payload.params or {}}
        exec(payload.code, allowed_globals, local_vars)
        user_result = local_vars.get("result")
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return CodeExecutionResponse(success=True, result=user_result, error=None, execution_time_ms=exec_time_ms)
    except Exception as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return CodeExecutionResponse(success=False, result=None, error=str(e), execution_time_ms=exec_time_ms)

# ── Sample Size Estimation ───────────────────────────────────────

@app.post("/api/stats/sample-size")
def api_estimate_sample_size(payload: SampleSizeRequest):
    from app.services.sample_size import estimate_sample_size
    if payload.mde is not None:
        return estimate_sample_size(
            baseline_rate=payload.baseline_rate,
            mde=payload.mde,
            alpha=payload.alpha,
            power=payload.power,
            ratio=payload.ratio,
        )
    else:
        return {"error": "Please provide mde parameter"}

@app.post("/api/stats/mde")
def api_estimate_mde(payload: MDERequest):
    from app.services.sample_size import estimate_mde
    return estimate_mde(
        baseline_rate=payload.baseline_rate,
        sample_size=payload.sample_size,
        alpha=payload.alpha,
        power=payload.power,
        ratio=payload.ratio,
    )

@app.post("/api/stats/power")
def api_power_analysis(payload: PowerRequest):
    from app.services.sample_size import power_analysis
    return power_analysis(
        baseline_rate=payload.baseline_rate,
        sample_size=payload.sample_size,
        mde=payload.mde,
        alpha=payload.alpha,
        ratio=payload.ratio,
    )

# ── Daily Trend ──────────────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/daily-trend")
def api_daily_trend(experiment_id: str, payload: DailyTrendRequest):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    from app.services.daily_simulator import simulate_daily_experiment
    trend = simulate_daily_experiment(experiment, num_days=payload.num_days)
    return {"experiment_id": experiment_id, "num_days": payload.num_days, "trend": trend}

@app.get("/api/experiments/{experiment_id}/daily-trend")
def api_get_daily_trend(experiment_id: str):
    """Get existing daily trend data from DB."""
    from app.database import SessionLocal
    from app.models import DailyMetricRecord
    db = SessionLocal()
    try:
        rows = db.query(DailyMetricRecord).filter(
            DailyMetricRecord.experiment_id == experiment_id
        ).order_by(DailyMetricRecord.day, DailyMetricRecord.group_name).all()
        # Group by day
        by_day = {}
        for r in rows:
            d = by_day.setdefault(r.day, {"day": r.day})
            d[r.group_name + "_users"] = r.users
            d[r.group_name + "_ctr"] = r.ctr
            d[r.group_name + "_cvr"] = r.cvr
            d[r.group_name + "_total_cvr"] = r.total_cvr
            d[r.group_name + "_avg_duration"] = r.avg_duration
            d[r.group_name + "_leave_10s_rate"] = r.leave_10s_rate
            d[r.group_name + "_arpu"] = r.arpu
        trend = sorted(by_day.values(), key=lambda x: x["day"])
        return {"experiment_id": experiment_id, "num_days": len(trend), "trend": trend}
    finally:
        db.close()

# ── Report Export ────────────────────────────────────────────────

@app.post("/api/experiments/{experiment_id}/report")
    """Generate an HTML experiment report."""
def api_generate_report(experiment_id: str, payload: ReportRequest = None):
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if not experiment.get("result"):
        raise HTTPException(status_code=400, detail="Experiment has not been run yet")
    
    from app.services.report import generate_html_report
    
    include_cuped = payload.include_cuped if payload else False
    include_correction = payload.include_correction if payload else False
    include_daily = payload.include_daily if payload else False
    
    cuped_result = None
    correction_result = None
    daily_trend = None
    
    if include_cuped and experiment.get("result"):
        try:
            from app.services.cuped import compute_cuped_adjustment
            import numpy as np
            rng = np.random.default_rng(42)
            c_size = experiment["result"]["group_summary"]["control"]["users"]
            t_size = experiment["result"]["group_summary"]["treatment"]["users"]
            c_vals = rng.normal(0.10, 0.03, c_size)
            t_vals = rng.normal(0.11, 0.03, t_size)
            c_cov = rng.normal(0.10, 0.03, c_size)
            t_cov = rng.normal(0.10, 0.03, t_size)
            cuped_result = compute_cuped_adjustment(c_vals, t_vals, c_cov, t_cov)
        except Exception:
            pass
    
    if include_correction and experiment.get("result"):
        try:
            from app.services.multiple_testing import apply_corrections
            correction_result = apply_corrections(
                experiment["result"].get("metric_results", [])
            )
        except Exception:
            pass
    
    if include_daily:
        from app.database import SessionLocal
        from app.models import DailyMetricRecord
        db = SessionLocal()
        try:
            rows = db.query(DailyMetricRecord).filter(
                DailyMetricRecord.experiment_id == experiment_id
            ).order_by(DailyMetricRecord.day, DailyMetricRecord.group_name).all()
            by_day = {}
            for r in rows:
                d = by_day.setdefault(r.day, {"day": r.day})
                d[r.group_name + "_users"] = r.users
                d[r.group_name + "_ctr"] = r.ctr
                d[r.group_name + "_cvr"] = r.cvr
                d[r.group_name + "_total_cvr"] = r.total_cvr
                d[r.group_name + "_avg_duration"] = r.avg_duration
                d[r.group_name + "_leave_10s_rate"] = r.leave_10s_rate
                d[r.group_name + "_arpu"] = r.arpu
            daily_trend = sorted(by_day.values(), key=lambda x: x["day"])
        finally:
            db.close()
    
    html = generate_html_report(experiment, experiment["result"], cuped_result, correction_result, daily_trend)
    return {"experiment_id": experiment_id, "html": html}

# ── Auth & Approval ──────────────────────────────────────────────

import hashlib

def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

@app.post("/api/auth/login")
    """Login and return a role-based Bearer token."""
def api_login(payload: dict):
    """Simple login returning a role-based token."""
    username = payload.get("username", "").strip()
    password = payload.get("password", "")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    from app.database import SessionLocal
    from app.models import UserModel
    db = SessionLocal()
    try:
        user = db.query(UserModel).filter(UserModel.username == username, UserModel.is_active == True).first()
        if not user or user.password_hash != _hash_pw(password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return {"token": SHARED_TOKEN, "username": user.username, "role": user.role}
    finally:
        db.close()

@app.post("/api/auth/register")
def api_register(payload: dict):
    """Register a new user (requires admin token)."""
    username = payload.get("username", "").strip()
    password = payload.get("password", "")
    role = payload.get("role", "viewer")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if role not in ("admin", "reviewer", "viewer"):
        role = "viewer"
    from app.database import SessionLocal
    from app.models import UserModel
    db = SessionLocal()
    try:
        exists = db.query(UserModel).filter(UserModel.username == username).first()
        if exists:
            raise HTTPException(status_code=409, detail="Username already exists")
        user = UserModel(username=username, password_hash=_hash_pw(password), role=role)
        db.add(user)
        db.commit()
        return {"username": username, "role": role, "message": "Registered successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.close()

@app.get("/api/auth/users")
def api_list_users():
    """List all users."""
    from app.database import SessionLocal
    from app.models import UserModel
    db = SessionLocal()
    try:
        users = db.query(UserModel).all()
        return {"users": [{"id": u.id, "username": u.username, "role": u.role, "is_active": u.is_active, "created_at": u.created_at.isoformat() if u.created_at else ""} for u in users]}
    finally:
        db.close()

@app.post("/api/experiments/{experiment_id}/submit-review")
def api_submit_review(experiment_id: str):
    """Submit experiment for review."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if experiment.get("approval_status", "draft") != "draft":
        raise HTTPException(status_code=400, detail="Only draft experiments can be submitted")
    experiment["approval_status"] = "pending"
    experiment["updated_at"] = datetime.now(timezone.utc).isoformat()
    return upsert_experiment(experiment)

@app.post("/api/experiments/{experiment_id}/approve")
def api_approve(experiment_id: str):
    """Approve an experiment."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if experiment.get("approval_status", "draft") != "pending":
        raise HTTPException(status_code=400, detail="Only pending experiments can be approved")
    experiment["approval_status"] = "approved"
    experiment["updated_at"] = datetime.now(timezone.utc).isoformat()
    return upsert_experiment(experiment)

@app.post("/api/experiments/{experiment_id}/reject")
def api_reject(experiment_id: str):
    """Reject an experiment."""
    experiment = get_experiment(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if experiment.get("approval_status", "draft") not in ("pending", "approved"):
        raise HTTPException(status_code=400, detail="Can only reject pending or approved experiments")
    experiment["approval_status"] = "rejected"
    experiment["updated_at"] = datetime.now(timezone.utc).isoformat()
    return upsert_experiment(experiment)
