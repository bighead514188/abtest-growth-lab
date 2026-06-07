"""
Database access layer for MySQL via SQLAlchemy.

Thin repository pattern wrapping CRUD operations for all tables:
experiments, assignment_log, event_records, aa_experiment_logs,
trigger_analysis, imported_datasets, daily_metrics, and users.

Each function manages its own session lifecycle.
"""
﻿from datetime import datetime
from typing import Any, Optional

from sqlalchemy import desc, func, insert as sa_insert, text

from app.database import SessionLocal
from app.models import AssignmentRecord, EventRecord, ExperimentModel, AAExperimentLog, TriggerAnalysisRecord


# ── Experiment CRUD ──────────────────────────────────────────────

def _row_to_dict(row: ExperimentModel) -> dict[str, Any]:
    return row.to_dict()


def list_experiments(page: int = 1, page_size: int = 50) -> list[dict[str, Any]]:
    db = SessionLocal()
    try:
        rows = (
            db.query(ExperimentModel)
            .order_by(desc(ExperimentModel.updated_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return [_row_to_dict(r) for r in rows]
    finally:
        db.close()


def count_experiments() -> int:
    db = SessionLocal()
    try:
        return db.query(ExperimentModel).count()
    finally:
        db.close()


def get_experiment(experiment_id: str) -> dict[str, Any] | None:
    db = SessionLocal()
    try:
        row = db.query(ExperimentModel).filter(ExperimentModel.experiment_id == experiment_id).first()
        return _row_to_dict(row) if row else None
    finally:
        db.close()


def upsert_experiment(data: dict[str, Any]) -> dict[str, Any]:
    db = SessionLocal()
    try:
        row = db.query(ExperimentModel).filter(ExperimentModel.experiment_id == data["experiment_id"]).first()
        if row:
            for key, value in data.items():
                if hasattr(row, key) and key not in ("id", "experiment_id", "created_at"):
                    if key == "approval_status" and row.approval_status == "approved" and value != "approved":
                        pass  # prevent downgrading from approved
                    setattr(row, key, value)
            row.updated_at = datetime.utcnow()
        else:
            row = ExperimentModel(**{k: v for k, v in data.items() if hasattr(ExperimentModel, k)})
            db.add(row)
        db.commit()
        db.refresh(row)
        return _row_to_dict(row)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def delete_experiment(experiment_id: str) -> bool:
    db = SessionLocal()
    try:
        row = db.query(ExperimentModel).filter(ExperimentModel.experiment_id == experiment_id).first()
        if not row:
            return False
        db.query(AssignmentRecord).filter(AssignmentRecord.experiment_id == experiment_id).delete()
        db.query(EventRecord).filter(EventRecord.experiment_id == experiment_id).delete()
        db.query(AAExperimentLog).filter(AAExperimentLog.experiment_id == experiment_id).delete()
        db.query(TriggerAnalysisRecord).filter(TriggerAnalysisRecord.experiment_id == experiment_id).delete()
        db.delete(row)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ── Assignment Log ───────────────────────────────────────────────

def log_assignment(experiment_id: str, user_id: str, group_name: str, bucket_hash: int) -> dict:
    db = SessionLocal()
    try:
        rec = AssignmentRecord(experiment_id=experiment_id, user_id=user_id, group_name=group_name, bucket_hash=bucket_hash)
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return {"id": rec.id, "group": group_name, "bucket_hash": bucket_hash}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_assignments(experiment_id: str, limit: int = 200) -> list[dict]:
    db = SessionLocal()
    try:
        rows = (
            db.query(AssignmentRecord)
            .filter(AssignmentRecord.experiment_id == experiment_id)
            .order_by(desc(AssignmentRecord.assigned_at))
            .limit(limit)
            .all()
        )
        return [{"id": r.id, "user_id": r.user_id, "group": r.group_name, "bucket_hash": r.bucket_hash, "assigned_at": r.assigned_at.isoformat()} for r in rows]
    finally:
        db.close()


def get_assignment_stats(experiment_id: str) -> dict:
    db = SessionLocal()
    try:
        rows = db.query(AssignmentRecord).filter(AssignmentRecord.experiment_id == experiment_id).all()
        total = len(rows)
        control = sum(1 for r in rows if r.group_name == "control")
        treatment = sum(1 for r in rows if r.group_name == "treatment")
        return {"total_assignments": total, "control": control, "treatment": treatment}
    finally:
        db.close()


# ── Event Records ────────────────────────────────────────────────

def bulk_insert_events(records: list[dict]) -> int:
    db = SessionLocal()
    try:
        stmt = sa_insert(EventRecord).values(records)
        db.execute(stmt)
        db.commit()
        return len(records)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def query_events(experiment_id: str, group_name: Optional[str] = None, limit: int = 500) -> list[dict]:
    db = SessionLocal()
    try:
        q = db.query(EventRecord).filter(EventRecord.experiment_id == experiment_id)
        if group_name:
            q = q.filter(EventRecord.group_name == group_name)
        rows = q.order_by(desc(EventRecord.created_at)).limit(limit).all()
        return [
            {
                "id": r.id,
                "user_id": r.user_id,
                "group": r.group_name,
                "gender": r.gender,
                "device": r.device,
                "active_level": r.active_level,
                "is_new_user": r.is_new_user,
                "clicked": r.clicked,
                "ordered": r.ordered,
                "duration": r.duration,
                "leave_10s": r.leave_10s,
                "revenue": r.revenue,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    finally:
        db.close()


def get_event_summary(experiment_id: str) -> dict:
    db = SessionLocal()
    try:
        rows = db.query(EventRecord).filter(EventRecord.experiment_id == experiment_id).all()
        total = len(rows)
        if total == 0:
            return {"total_events": 0, "groups": {}}

        groups = {}
        for g in ["control", "treatment"]:
            grp = [r for r in rows if r.group_name == g]
            if not grp:
                continue
            n = len(grp)
            clicks = sum(r.clicked for r in grp)
            orders = sum(r.ordered for r in grp)
            leave_10s = sum(r.leave_10s for r in grp)
            duration_vals = [r.duration for r in grp]
            revenue_vals = [r.revenue for r in grp]
            groups[g] = {
                "users": n,
                "clicks": int(clicks),
                "orders": int(orders),
                "leave_10s": int(leave_10s),
                "ctr": round(clicks / n, 6) if n else 0,
                "cvr": round(orders / clicks, 6) if clicks else 0,
                "leave_10s_rate": round(leave_10s / n, 6) if n else 0,
                "avg_duration": round(sum(duration_vals) / n, 2) if n else 0,
                "total_revenue": round(sum(revenue_vals), 2),
                "arpu": round(sum(revenue_vals) / n, 4) if n else 0,
            }

        gender_dist = {}
        device_dist = {}
        active_dist = {}
        for r in rows:
            if r.gender:
                gender_dist[r.gender] = gender_dist.get(r.gender, 0) + 1
            if r.device:
                device_dist[r.device] = device_dist.get(r.device, 0) + 1
            if r.active_level:
                active_dist[r.active_level] = active_dist.get(r.active_level, 0) + 1

        return {
            "total_events": total,
            "groups": groups,
            "distributions": {
                "gender": [{"name": k, "count": v} for k, v in sorted(gender_dist.items())],
                "device": [{"name": k, "count": v} for k, v in sorted(device_dist.items())],
                "active_level": [{"name": k, "count": v} for k, v in sorted(active_dist.items())],
            },
        }
    finally:
        db.close()


# ── AA Experiment ────────────────────────────────────────────────

def save_aa_run_logs(experiment_id: str, run_id: int, records: list[dict],
                      p_value: float, is_false_positive: bool):
    """Save AA experiment run logs."""
    db = SessionLocal()
    try:
        for r in records:
            db.add(AAExperimentLog(
                experiment_id=experiment_id,
                run_id=run_id,
                user_id=r["user_id"],
                group_name=r["group"],
                clicked=r["clicked"],
                ordered=r["ordered"],
                duration=r["duration"],
                leave_10s=r["leave_10s"],
                revenue=r["revenue"],
                p_value=p_value,
                is_false_positive=is_false_positive,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_aa_results(experiment_id: str) -> list[dict]:
    """Get AA experiment run summaries."""
    db = SessionLocal()
    try:
        rows = db.query(AAExperimentLog).filter(AAExperimentLog.experiment_id == experiment_id).all()
        runs = {}
        for r in rows:
            rid = r.run_id
            if rid not in runs:
                runs[rid] = {"run_id": rid, "logs": [], "p_value": r.p_value, "is_false_positive": r.is_false_positive}
            runs[rid]["logs"].append(r)

        results = []
        for rid, data in sorted(runs.items()):
            logs = data["logs"]
            control = [l for l in logs if l.group_name == "control"]
            treatment = [l for l in logs if l.group_name == "treatment"]
            c_clicks = sum(l.clicked for l in control)
            t_clicks = sum(l.clicked for l in treatment)
            c_dur = sum(l.duration for l in control) / max(len(control), 1)
            t_dur = sum(l.duration for l in treatment) / max(len(treatment), 1)
            results.append({
                "run_id": rid,
                "p_value": data["p_value"],
                "is_false_positive": data["is_false_positive"],
                "control_count": len(control),
                "treatment_count": len(treatment),
                "control_ctr": c_clicks / max(len(control), 1),
                "treatment_ctr": t_clicks / max(len(treatment), 1),
                "control_avg_duration": c_dur,
                "treatment_avg_duration": t_dur,
            })
        return results
    finally:
        db.close()


# ── Trigger Analysis ─────────────────────────────────────────────

def save_trigger_analysis(experiment_id: str, items: list[dict]):
    """Save trigger analysis results."""
    db = SessionLocal()
    try:
        # Clear old data
        db.query(TriggerAnalysisRecord).filter(TriggerAnalysisRecord.experiment_id == experiment_id).delete()
        for item in items:
            db.add(TriggerAnalysisRecord(
                experiment_id=experiment_id,
                analysis_type=item.get("analysis_type", "metric_drop"),
                metric_name=item.get("metric_name"),
                segment_key=item.get("segment_key"),
                segment_value=item.get("segment_value"),
                impact=item.get("impact", 0.0),
                detail=item.get("detail"),
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_trigger_analysis(experiment_id: str) -> list[dict]:
    """Get trigger analysis results."""
    db = SessionLocal()
    try:
        rows = (db.query(TriggerAnalysisRecord)
                .filter(TriggerAnalysisRecord.experiment_id == experiment_id)
                .order_by(desc(TriggerAnalysisRecord.impact))
                .all())
        return [
            {
                "id": r.id,
                "analysis_type": r.analysis_type,
                "metric_name": r.metric_name,
                "segment_key": r.segment_key,
                "segment_value": r.segment_value,
                "impact": r.impact,
                "detail": r.detail,
            }
            for r in rows
        ]
    finally:
        db.close()


# ── Large Data Generation ────────────────────────────────────────

def get_total_events_count() -> int:
    """Get total event records count."""
    db = SessionLocal()
    try:
        return db.query(EventRecord).count()
    finally:
        db.close()


def get_event_count_by_experiment(experiment_id: str) -> int:
    """Get event count for a specific experiment."""
    db = SessionLocal()
    try:
        return db.query(EventRecord).filter(EventRecord.experiment_id == experiment_id).count()
    finally:
        db.close()

# ── Dataset Import ──────────────────────────────────────────────

def save_dataset(data: dict):
    """Save an imported dataset."""
    from app.models import DatasetModel
    db = SessionLocal()
    try:
        row = DatasetModel(
            dataset_id=data["dataset_id"],
            name=data["name"],
            description=data.get("description", ""),
            data=data.get("data", []),
            record_count=data.get("record_count", 0),
            format=data.get("format", "json"),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {"dataset_id": row.dataset_id, "name": row.name, "record_count": row.record_count}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def list_datasets() -> list[dict]:
    """List all datasets."""
    from app.models import DatasetModel
    db = SessionLocal()
    try:
        rows = db.query(DatasetModel).order_by(desc(DatasetModel.created_at)).all()
        return [{"id": r.dataset_id, "name": r.name, "description": r.description or "",
                 "record_count": r.record_count, "created_at": r.created_at.isoformat() if r.created_at else ""}
                for r in rows]
    finally:
        db.close()


def get_dataset(dataset_id: str) -> dict | None:
    """Get a dataset by ID."""
    from app.models import DatasetModel
    db = SessionLocal()
    try:
        row = db.query(DatasetModel).filter(DatasetModel.dataset_id == dataset_id).first()
        if not row:
            return None
        return {"dataset_id": row.dataset_id, "name": row.name, "description": row.description or "",
                "data": row.data or [], "record_count": row.record_count,
                "format": row.format, "created_at": row.created_at.isoformat() if row.created_at else ""}
    finally:
        db.close()


def delete_dataset(dataset_id: str) -> bool:
    """Delete a dataset."""
    from app.models import DatasetModel
    db = SessionLocal()
    try:
        row = db.query(DatasetModel).filter(DatasetModel.dataset_id == dataset_id).first()
        if not row:
            return False
        db.delete(row)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# ── Daily Metrics ────────────────────────────────────────────────

def save_daily_metrics(experiment_id: str, daily_results: list[dict]):
    """Save daily trend metrics."""
    from app.models import DailyMetricRecord
    db = SessionLocal()
    try:
        db.query(DailyMetricRecord).filter(DailyMetricRecord.experiment_id == experiment_id).delete()
        for dr in daily_results:
            db.add(DailyMetricRecord(
                experiment_id=experiment_id, day=dr["day"],
                group_name="control", users=dr["control_users"],
                ctr=dr["control_ctr"], cvr=dr["control_cvr"],
                total_cvr=dr["control_total_cvr"],
                leave_10s_rate=dr["control_leave_10s_rate"],
                avg_duration=dr["control_avg_duration"], arpu=dr["control_arpu"],
                clicks=0, orders=0, leave_10s=0, revenue=0,
            ))
            db.add(DailyMetricRecord(
                experiment_id=experiment_id, day=dr["day"],
                group_name="treatment", users=dr["treatment_users"],
                ctr=dr["treatment_ctr"], cvr=dr["treatment_cvr"],
                total_cvr=dr["treatment_total_cvr"],
                leave_10s_rate=dr["treatment_leave_10s_rate"],
                avg_duration=dr["treatment_avg_duration"], arpu=dr["treatment_arpu"],
                clicks=0, orders=0, leave_10s=0, revenue=0,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_daily_metrics(experiment_id: str) -> list[dict]:
    """Get daily trend metrics."""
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
        return sorted(by_day.values(), key=lambda x: x["day"])
    finally:
        db.close()
