import json
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, JSON, Index

from app.database import Base


# ── Experiment Model ─────────────────────────────────────────────────
# Core experiment metadata, parameters, and results.
# Supports AB/AA experiments with configurable baselines, metrics,
# multi-layer splitting, approval workflow, and daily trend storage.
class ExperimentModel(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), unique=True, nullable=False, index=True)

    # Basic info
    name = Column(String(80), nullable=False)
    description = Column(Text, default="")
    hypothesis = Column(Text, nullable=True)
    owner = Column(String(80), nullable=True)
    team = Column(String(80), nullable=True)

    # Traffic & variants
    sample_size = Column(Integer, default=10000)
    control_ratio = Column(Float, default=0.5)
    treatment_ratio = Column(Float, default=0.5)
    num_variants = Column(Integer, default=2)
    variant_names = Column(JSON, nullable=True)

    # Metrics
    primary_metric = Column(String(30), default="ctr")
    guardrail_metrics = Column(JSON, nullable=True)
    driver_metrics = Column(JSON, nullable=True)
    oec_weights = Column(JSON, nullable=True)

    # Baseline parameters (control group defaults)
    baseline_ctr = Column(Float, default=0.10)
    treatment_ctr_lift = Column(Float, default=0.10)
    baseline_cvr = Column(Float, default=0.06)
    treatment_cvr_lift = Column(Float, default=0.05)
    baseline_duration = Column(Float, default=35.0)
    treatment_duration_lift = Column(Float, default=0.05)

    # Simulation flags
    enable_srm_bug = Column(Boolean, default=False)
    enable_segment_effect = Column(Boolean, default=True)

    # Experiment type & splitting
    experiment_type = Column(String(10), default="AB")        # AB | AA
    split_method = Column(String(20), default="single_layer")  # single_layer | orthogonal
    hash_algorithm = Column(String(20), default="md5")         # md5 | sha256 | murmur
    layer_id = Column(String(20), nullable=True)
    layer_name = Column(String(50), nullable=True)

    # Statistical settings
    confidence_level = Column(Float, nullable=True)
    mde_absolute = Column(Float, nullable=True)
    mde_relative = Column(Float, nullable=True)
    pre_experiment_metric = Column(String(30), nullable=True)

    # Status & approval
    status = Column(String(20), default="created")
    priority = Column(String(20), default="normal")
    reviewer = Column(String(80), nullable=True)
    review_notes = Column(Text, nullable=True)
    approval_status = Column(String(20), default="draft")    # draft | pending | approved | rejected

    # Scheduling
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    schedule_interval = Column(String(20), default="1d")
    min_runtime_days = Column(Integer, default=7)

    # Results
    result = Column(JSON, nullable=True)
    advanced_result = Column(JSON, nullable=True)
    daily_results = Column(JSON, nullable=True)
    final_report = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    archived_at = Column(DateTime, nullable=True)

    def to_dict(self) -> dict:
        """Serialize model to dict, converting datetime fields to ISO format."""
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        for field in ("created_at", "updated_at", "start_date", "end_date",
                       "started_at", "finished_at", "archived_at"):
            val = d.get(field)
            if val and hasattr(val, "isoformat"):
                d[field] = val.isoformat()
            elif val is None:
                d[field] = None
        return d


# ── Assignment Record ────────────────────────────────────────────────
# Logs user-to-group assignments for audit and SRM checks.
class AssignmentRecord(Base):
    __tablename__ = "assignment_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), nullable=False)
    user_id = Column(String(100), nullable=False)
    group_name = Column(String(20), nullable=False)
    bucket_hash = Column(Integer, nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("idx_exp_user", "experiment_id", "user_id"),)


# ── Event Record ─────────────────────────────────────────────────────
# User behavior events: clicks, orders, duration, revenue, etc.
class EventRecord(Base):
    __tablename__ = "event_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), nullable=False)
    user_id = Column(String(100), nullable=False)
    group_name = Column(String(20), nullable=False)

    # User attributes
    gender = Column(String(10), nullable=True)
    device = Column(String(20), nullable=True)
    active_level = Column(String(20), nullable=True)
    is_new_user = Column(Boolean, default=False)

    # Behavior metrics
    clicked = Column(Boolean, default=False)
    ordered = Column(Boolean, default=False)
    duration = Column(Float, default=0.0)
    leave_10s = Column(Boolean, default=False)
    revenue = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("idx_exp_group", "experiment_id", "group_name"),)


# ── AA Experiment Log ────────────────────────────────────────────────
# Records per-run AA experiment results for false-positive rate analysis.
class AAExperimentLog(Base):
    __tablename__ = "aa_experiment_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), nullable=False)
    run_id = Column(Integer, default=0)
    user_id = Column(String(100), nullable=False)
    group_name = Column(String(20), nullable=False)
    clicked = Column(Boolean, default=False)
    ordered = Column(Boolean, default=False)
    duration = Column(Float, default=0.0)
    leave_10s = Column(Boolean, default=False)
    revenue = Column(Float, default=0.0)
    p_value = Column(Float, nullable=True)
    is_false_positive = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("idx_aa_exp_run", "experiment_id", "run_id"),)


# ── Trigger Analysis Record ──────────────────────────────────────────
# Stores trigger-condition analysis results per experiment.
class TriggerAnalysisRecord(Base):
    __tablename__ = "trigger_analysis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), nullable=False)
    analysis_type = Column(String(30), default="metric_drop")
    metric_name = Column(String(30), nullable=True)
    segment_key = Column(String(30), nullable=True)
    segment_value = Column(String(50), nullable=True)
    impact = Column(Float, default=0.0)
    detail = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("idx_ta_exp", "experiment_id"),)


# ── Imported Dataset Model ───────────────────────────────────────────
# User-uploaded custom datasets (JSON/CSV/TXT) for custom experiments.
class DatasetModel(Base):
    __tablename__ = "imported_datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(80), nullable=False)
    description = Column(Text, default="")
    data = Column(JSON, nullable=True)
    record_count = Column(Integer, default=0)
    format = Column(String(20), default="json")
    created_at = Column(DateTime, default=datetime.utcnow)


# ── Daily Metric Record ──────────────────────────────────────────────
# Per-day cumulative metrics for trend visualization.
class DailyMetricRecord(Base):
    __tablename__ = "daily_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(String(20), nullable=False)
    day = Column(Integer, nullable=False)
    group_name = Column(String(20), nullable=False)

    # Counts
    users = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    orders = Column(Integer, default=0)
    leave_10s = Column(Integer, default=0)

    # Financial
    revenue = Column(Float, default=0.0)

    # Computed metrics
    ctr = Column(Float, default=0.0)
    cvr = Column(Float, default=0.0)
    total_cvr = Column(Float, default=0.0)
    leave_10s_rate = Column(Float, default=0.0)
    avg_duration = Column(Float, default=0.0)
    arpu = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("idx_dm_exp_day", "experiment_id", "day"),)


# ── User Model ───────────────────────────────────────────────────────
# User accounts with role-based access control.
class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), default="viewer")  # admin | reviewer | viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
