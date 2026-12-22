from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    dataset_available: bool
    dataset_dir: str
    artifacts: Dict[str, bool]
    sqlite_ready: bool
    timestamp: str


class IntegrityWarning(BaseModel):
    severity: str  # blocker, warning, info
    code: str
    title: str
    detail: str


class MaintenanceBreakdownItem(BaseModel):
    notification_type: str
    train_count: int
    val_count: int
    total_count: int


class OverviewResponse(BaseModel):
    dataset_available: bool
    data_integrity_status: str  # verified, limited, blocked
    data_integrity_warnings: List[IntegrityWarning]
    counts: Dict[str, Optional[int]]
    maintenance_breakdown: List[MaintenanceBreakdownItem]
    risk_summary: Dict[str, Any]
    model_summary: Dict[str, Any]
    risk_tier_policy: Dict[str, Any]
    artifacts_status: Dict[str, bool]


class RankingItem(BaseModel):
    rank: int
    transformer_id: str
    id_type: str
    window_start: Optional[str] = None
    window_end: Optional[str] = None
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None
    predicted_label: Optional[int] = None
    notification_count: Optional[int] = None
    failure_count: Optional[int] = None
    preventive_count: Optional[int] = None
    last_event_date: Optional[str] = None
    data_completeness: str
    has_master_join: bool = False
    has_loading_join: bool = False


class RankingsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    scoring_available: bool
    scoring_source: Optional[str] = None
    risk_tier_policy: Dict[str, Any]
    items: List[RankingItem]
    integrity_note: str


class MaintenanceEvent(BaseModel):
    split: str
    notification_type: Optional[str] = None
    notif_date: Optional[str] = None
    malfunct_start: Optional[str] = None
    malfunct_end: Optional[str] = None
    notification_text: Optional[str] = None
    functional_location_text: Optional[str] = None
    equipment_text: Optional[str] = None
    parts_serviced: Optional[str] = None


class InspectionCreateRequest(BaseModel):
    priority: str = Field(..., description="Critical, High, Medium, Low, or Deferred")
    status: str = Field(default="Scheduled")
    recommended_action: Optional[str] = Field(default=None, max_length=128)
    inspector_name: Optional[str] = Field(default=None, max_length=128)
    notes: Optional[str] = Field(default=None, max_length=2000)


class InspectionRecordOut(BaseModel):
    id: int
    transformer_id: str
    priority: str
    status: str
    recommended_action: Optional[str] = None
    inspector_name: Optional[str] = None
    notes: Optional[str] = None
    created_at: str


class TransformerProfileResponse(BaseModel):
    transformer_id: str
    id_type: str
    found_in_candidates: bool
    found_in_maintenance: bool
    found_in_master: bool
    window_start: Optional[str] = None
    window_end: Optional[str] = None
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None
    rank: Optional[int] = None
    predicted_label: Optional[int] = None
    attributes: Dict[str, Any]
    maintenance_history: List[MaintenanceEvent]
    explanation: Dict[str, Any]
    missing_data_warnings: List[str]
    inspections: List[InspectionRecordOut]


class AnalyticsResponse(BaseModel):
    event_distribution: List[Dict[str, Any]]
    monthly_events: List[Dict[str, Any]]
    loading_band_distribution: List[Dict[str, Any]]
    risk_histogram: List[Dict[str, Any]]
    feature_importance: List[Dict[str, Any]]
    pr_curve: List[Dict[str, Any]]
    roc_curve: List[Dict[str, Any]]
    top_parts_serviced: List[Dict[str, Any]]
    notes: List[str]


class ModelResponse(BaseModel):
    model_available: bool
    selected_model: Optional[str] = None
    problem_framing: str
    feature_count: Optional[int] = None
    feature_columns: List[str]
    validation_metrics: Dict[str, Any]
    hidden_test_status: Dict[str, Any]
    algorithm_comparison: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    risk_tier_policy: Dict[str, Any]
    artifacts: Dict[str, bool]


class PredictResponse(BaseModel):
    status: str
    source: str
    candidate_count: int
    scored_count: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    message: str
    predictions: List[RankingItem]


class AuditLogOut(BaseModel):
    id: int
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    actor: str
    details: Optional[str] = None
    created_at: str
