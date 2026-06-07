from typing import Literal, Optional, Any
from pydantic import BaseModel, Field, model_validator

# ── Type Aliases ─────────────────────────────────────────────────────

MetricName = Literal[
    "ctr",
    "cvr",
    "total_cvr",
    "avg_duration",
    "leave_10s_rate",
    "arpu",
]

HashAlgorithm = Literal["md5", "sha1", "jdb", "murmur"]
SplitMethod = Literal["single_layer", "orthogonal"]
ExperimentType = Literal["AB", "AA"]


# ── Experiment CRUD Schemas ─────────────────────────────────────────

class ExperimentCreate(BaseModel):
    """Schema for creating a new experiment."""
    name: str = Field(..., min_length=1, max_length=80)
    description: str = ""
    sample_size: int = Field(10000, ge=1000, le=500000)
    control_ratio: float = Field(0.5, gt=0, lt=1)
    treatment_ratio: float = Field(0.5, gt=0, lt=1)
    primary_metric: MetricName = "ctr"
    guardrail_metric: MetricName = "leave_10s_rate"
    baseline_ctr: float = Field(0.10, ge=0.001, le=0.9)
    treatment_ctr_lift: float = Field(0.10, ge=-0.9, le=2.0)
    baseline_cvr: float = Field(0.06, ge=0.001, le=0.9)
    treatment_cvr_lift: float = Field(0.05, ge=-0.9, le=2.0)
    baseline_duration: float = Field(35.0, ge=1.0, le=3600.0)
    treatment_duration_lift: float = Field(0.05, ge=-0.9, le=2.0)
    enable_srm_bug: bool = False
    enable_segment_effect: bool = True
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    schedule_interval: str = "1d"
    experiment_type: ExperimentType = "AB"
    split_method: SplitMethod = "single_layer"
    hash_algorithm: HashAlgorithm = "md5"
    layer_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_ratio(self):
        if abs((self.control_ratio + self.treatment_ratio) - 1.0) > 1e-6:
            raise ValueError("control_ratio + treatment_ratio must equal 1.0")
        return self


class ExperimentUpdate(BaseModel):
    """Schema for updating an existing experiment (all fields optional)."""
    name: Optional[str] = Field(None, min_length=1, max_length=80)
    description: Optional[str] = None
    sample_size: Optional[int] = Field(None, ge=1000, le=500000)
    control_ratio: Optional[float] = Field(None, gt=0, lt=1)
    treatment_ratio: Optional[float] = Field(None, gt=0, lt=1)
    primary_metric: Optional[MetricName] = None
    guardrail_metric: Optional[MetricName] = None
    baseline_ctr: Optional[float] = Field(None, ge=0.001, le=0.9)
    treatment_ctr_lift: Optional[float] = Field(None, ge=-0.9, le=2.0)
    baseline_cvr: Optional[float] = Field(None, ge=0.001, le=0.9)
    treatment_cvr_lift: Optional[float] = Field(None, ge=-0.9, le=2.0)
    baseline_duration: Optional[float] = Field(None, ge=1.0, le=3600.0)
    treatment_duration_lift: Optional[float] = Field(None, ge=-0.9, le=2.0)
    enable_srm_bug: Optional[bool] = None
    enable_segment_effect: Optional[bool] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    schedule_interval: Optional[str] = None
    experiment_type: Optional[ExperimentType] = None
    split_method: Optional[SplitMethod] = None
    hash_algorithm: Optional[HashAlgorithm] = None
    layer_id: Optional[str] = None


class Experiment(ExperimentCreate):
    """Full experiment response including system-managed fields."""
    experiment_id: str
    status: Literal["created", "running", "finished"] = "created"
    created_at: str
    updated_at: str
    result: Optional[dict[str, Any]] = None


class RunResponse(BaseModel):
    """Response returned after running an experiment simulation."""
    experiment_id: str
    status: str
    result: dict[str, Any]


# ── Assignment Schemas ───────────────────────────────────────────────

class AssignRequest(BaseModel):
    """Request to assign a user to an experiment group."""
    experiment_id: str
    user_id: str = Field(..., min_length=1, max_length=100)


class AssignResponse(BaseModel):
    """Assignment result: which group the user landed in."""
    experiment_id: str
    user_id: str
    bucket_hash: int
    group: str


class AssignmentLogItem(BaseModel):
    """Historical assignment log entry."""
    id: int
    user_id: str
    group: str
    bucket_hash: int
    assigned_at: str


# ── Event Schemas ────────────────────────────────────────────────────

class EventItem(BaseModel):
    """Single user behavior event record."""
    id: int
    user_id: str
    group: str
    gender: Optional[str] = None
    device: Optional[str] = None
    active_level: Optional[str] = None
    is_new_user: Optional[bool] = None
    clicked: Optional[bool] = None
    ordered: Optional[bool] = None
    duration: Optional[float] = None
    leave_10s: Optional[bool] = None
    revenue: Optional[float] = None
    created_at: Optional[str] = None


# ── Pagination ───────────────────────────────────────────────────────

class PaginatedExperiments(BaseModel):
    items: list[Experiment]
    total: int
    page: int
    page_size: int


# ── AA Experiment Schemas ────────────────────────────────────────────

class AAExperimentRun(BaseModel):
    """Request to run multiple iterations of an AA experiment."""
    experiment_id: str
    num_runs: int = Field(100, ge=1, le=1000)
    sample_size_per_run: Optional[int] = None


class AAExperimentResult(BaseModel):
    """AA experiment summary: false-positive rates across runs."""
    experiment_id: str
    num_runs: int
    false_positive_rate: float
    avg_p_value: float
    metric_results: list[dict[str, Any]] = []


# ── Multi-Assign Schemas ─────────────────────────────────────────────

class MultiAssignRequest(BaseModel):
    """Batch assignment for orthogonal layer experiments."""
    experiment_ids: list[str]
    user_id: str


class MultiAssignResponse(BaseModel):
    """Result of multi-layer assignment."""
    user_id: str
    assignments: list[AssignResponse]


# ── Data Volume Schemas ──────────────────────────────────────────────

class LargeDataRequest(BaseModel):
    """Request for large-scale simulation data generation."""
    experiment_id: str
    sample_size: int = Field(100000, ge=10000, le=1000000)


# ── Trigger Analysis Schemas ─────────────────────────────────────────

class TriggerCondition(BaseModel):
    field: str
    operator: str
    value: Any


class TriggerGroup(BaseModel):
    conditions: list[TriggerCondition] = []


class TriggerAnalysisItem(BaseModel):
    segment: str
    control_metric: float
    treatment_metric: float
    lift: float
    p_value: float
    is_significant: bool
    sample_size: int


class TriggerAnalysisRequest(BaseModel):
    experiment_id: str
    metric: str = "ctr"
    trigger_groups: list[TriggerGroup] = []


# ── Time Slice Schemas ───────────────────────────────────────────────

class TimeSliceRequest(BaseModel):
    """Request to simulate experiment results across time slices."""
    slices: int = Field(5, ge=1, le=20)
    total_duration: int = Field(7, ge=1, le=365)
    slice_durations: list[str] = []
    trigger_scopes: list[list[TriggerGroup]] = []


class TimeSliceResult(BaseModel):
    """Single time-slice result with trigger scope info."""
    slice: int
    duration_label: str
    trigger_description: str
    qualified_users: int
    excluded_users: int
    users_per_group: dict
    primary_metric: dict
    decision: str


class TimeSliceResponse(BaseModel):
    """Aggregated time-slice simulation results."""
    experiment_id: str
    total_slices: int
    slices: list[TimeSliceResult]


# ── Dataset Import Schemas ───────────────────────────────────────────

class DatasetImportRequest(BaseModel):
    """Request to import a custom dataset."""
    name: str = Field(..., min_length=1, max_length=80)
    description: str = ""
    data: list[dict] = Field(..., min_length=1)
    format: str = "json"


class DatasetInfo(BaseModel):
    """Dataset metadata for list views."""
    id: str
    name: str
    description: str
    record_count: int
    created_at: str


# ── Custom Code Execution Schemas ────────────────────────────────────

class CodeExecutionRequest(BaseModel):
    """Request to execute custom Python/SQL metric code."""
    code_type: str = "metric"  # metric | model_train | model_predict
    code: str
    dataset_id: Optional[str] = None
    experiment_id: Optional[str] = None
    params: Optional[dict] = None


class CodeExecutionResponse(BaseModel):
    """Result of custom code execution."""
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: float


# ── Sample Size / Power Analysis Schemas ─────────────────────────────

class SampleSizeRequest(BaseModel):
    """Request to calculate required sample size."""
    baseline_rate: float = Field(0.10, gt=0, le=1)
    mde: Optional[float] = Field(None, gt=0, le=1)
    sample_size: Optional[int] = Field(None, ge=100, le=100000000)
    alpha: float = Field(0.05, gt=0, lt=1)
    power: float = Field(0.80, gt=0, lt=1)
    ratio: float = Field(1.0, gt=0, le=10)


class SampleSizeResult(BaseModel):
    """Calculated sample size result."""
    baseline_rate: float
    mde_absolute: float
    mde_relative: float
    required_control: int
    required_treatment: int
    required_total: int
    alpha: float
    power: float


class MDERequest(BaseModel):
    """Request to calculate minimum detectable effect."""
    baseline_rate: float = Field(0.10, gt=0, le=1)
    sample_size: int = Field(10000, ge=100, le=100000000)
    alpha: float = Field(0.05, gt=0, lt=1)
    power: float = Field(0.80, gt=0, lt=1)
    ratio: float = Field(1.0, gt=0, le=10)


class PowerRequest(BaseModel):
    """Request to calculate statistical power."""
    baseline_rate: float = Field(0.10, gt=0, le=1)
    sample_size: int = Field(10000, ge=100, le=100000000)
    mde: float = Field(0.01, gt=0, le=1)
    alpha: float = Field(0.05, gt=0, lt=1)
    ratio: float = Field(1.0, gt=0, le=10)


# ── Daily Trend Schemas ──────────────────────────────────────────────

class DailyTrendRequest(BaseModel):
    """Request to compute daily cumulative metric trends."""
    experiment_id: str
    num_days: int = Field(7, ge=1, le=90)


class DailyTrendItem(BaseModel):
    """Single day's cumulative metrics for both groups."""
    day: int
    control_users: int
    treatment_users: int
    control_ctr: float
    treatment_ctr: float
    control_cvr: float
    treatment_cvr: float
    control_total_cvr: float
    treatment_total_cvr: float
    control_avg_duration: float
    treatment_avg_duration: float
    control_leave_10s_rate: float
    treatment_leave_10s_rate: float
    control_arpu: float
    treatment_arpu: float


class DailyTrendResponse(BaseModel):
    """Daily trend response for chart visualization."""
    experiment_id: str
    num_days: int
    trend: list[DailyTrendItem]


# ── Report Schemas ───────────────────────────────────────────────────

class ReportRequest(BaseModel):
    """Request to generate an HTML experiment report."""
    experiment_id: str
    include_cuped: bool = False
    include_correction: bool = False
    include_daily: bool = False


class ReportResponse(BaseModel):
    """Generated HTML report."""
    experiment_id: str
    html: str
