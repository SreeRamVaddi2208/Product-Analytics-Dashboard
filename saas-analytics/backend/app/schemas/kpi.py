from pydantic import BaseModel
from typing import Any, List, Optional
from datetime import date, datetime


class MRRDataPoint(BaseModel):
    month: datetime
    total_mrr: float
    active_subscriptions: int


class ChurnDataPoint(BaseModel):
    month: datetime
    active_count: int
    churned_count: int
    churn_rate_pct: float


class DAUDataPoint(BaseModel):
    day: date
    dau: int


class ARPUDataPoint(BaseModel):
    month: datetime
    arpu: float


class FeatureAdoptionItem(BaseModel):
    feature_name: str
    unique_users: int
    total_events: int


class KPISummary(BaseModel):
    total_mrr: Optional[float] = 0
    active_subscriptions: Optional[int] = 0
    dau: Optional[int] = 0
    mau: Optional[int] = 0
    churn_rate_pct: Optional[float] = 0


class PipelineRunItem(BaseModel):
    run_id: str
    source_name: str
    status: str
    rows_extracted: int
    rows_loaded: int
    error_message: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class DataResponse(BaseModel):
    data: List[Any]
