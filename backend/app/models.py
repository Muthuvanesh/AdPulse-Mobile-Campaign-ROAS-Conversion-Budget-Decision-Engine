from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CampaignStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    LIMITED = "LIMITED"


class DecisionAction(str, Enum):
    SCALE = "SCALE"
    REALLOCATE = "REALLOCATE"
    OPTIMIZE_CREATIVE = "OPTIMIZE_CREATIVE"
    CAP_BID = "CAP_BID"
    PAUSE = "PAUSE"
    HOLD = "HOLD"


class PriorityLevel(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class DecisionStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    DISMISSED = "DISMISSED"


class DailyCampaignMetric(BaseModel):
    date: date
    campaign_id: str
    campaign_name: str
    channel: str
    platform: str  # iOS | Android
    geo: str
    objective: str
    daily_budget: float = Field(ge=0)
    spend: float = Field(ge=0)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    installs: int = Field(ge=0)
    trials: int = Field(ge=0)
    conversions: int = Field(ge=0)
    d1_revenue: float = Field(ge=0)
    d7_revenue: float = Field(ge=0)
    d30_revenue: float = Field(ge=0)
    predicted_ltv_revenue: float = Field(ge=0)
    target_roas: float = Field(gt=0)
    status: CampaignStatus = CampaignStatus.ACTIVE


class PortfolioKPIs(BaseModel):
    total_spend: float
    total_daily_budget: float
    total_impressions: int
    total_clicks: int
    total_installs: int
    total_trials: int
    total_conversions: int
    d1_revenue: float
    d7_revenue: float
    d30_revenue: float
    predicted_ltv_revenue: float
    ctr: float
    ipm: float
    cpi: float
    cpa: float
    install_to_trial_cvr: float
    trial_to_paid_cvr: float
    install_to_paid_cvr: float
    d1_roas: float
    d7_roas: float
    d30_roas: float
    ltv_roas: float
    blended_target_roas: float
    avg_payback_days: float
    spend_delta_pct: float
    roas_delta_pct: float
    cpa_delta_pct: float
    conversions_delta_pct: float


class DailyTrendPoint(BaseModel):
    date: str
    spend: float
    installs: int
    trials: int
    conversions: int
    d7_revenue: float
    d30_revenue: float
    predicted_ltv_revenue: float
    d30_roas: float
    ltv_roas: float
    cpa: float
    cpi: float


class DimensionBreakdown(BaseModel):
    dimension: str
    key: str
    spend: float
    spend_share_pct: float
    installs: int
    trials: int
    conversions: int
    d7_revenue: float
    d30_revenue: float
    predicted_ltv_revenue: float
    cpi: float
    cpa: float
    d7_roas: float
    d30_roas: float
    ltv_roas: float
    install_to_paid_cvr: float
    campaigns_count: int


class FunnelStage(BaseModel):
    stage: str
    count: int
    conversion_from_prev_pct: float
    conversion_from_top_pct: float
    cost_per_unit: float


class CampaignSummary(BaseModel):
    campaign_id: str
    campaign_name: str
    channel: str
    platform: str
    geo: str
    objective: str
    status: CampaignStatus
    current_daily_budget: float
    recommended_daily_budget: float
    avg_daily_spend_7d: float
    total_spend: float
    impressions: int
    clicks: int
    installs: int
    trials: int
    conversions: int
    d1_revenue: float
    d7_revenue: float
    d30_revenue: float
    predicted_ltv_revenue: float
    ctr: float
    ipm: float
    cpi: float
    cpa: float
    install_to_trial_cvr: float
    trial_to_paid_cvr: float
    d1_roas: float
    d7_roas: float
    d30_roas: float
    ltv_roas: float
    target_roas: float
    marginal_roas: float
    payback_days: float
    budget_utilization_pct: float
    ctr_delta_pct: float
    cpa_delta_pct: float
    roas_delta_pct: float
    recommended_action: DecisionAction
    confidence: int


class CampaignDetail(BaseModel):
    summary: CampaignSummary
    daily_series: List[DailyTrendPoint]
    response_curve: List["ResponseCurvePoint"]
    decision: "DecisionItem"


class ResponseCurvePoint(BaseModel):
    daily_spend: float
    predicted_revenue: float
    predicted_roas: float
    marginal_roas: float


class OptimizationRequest(BaseModel):
    total_daily_budget: Optional[float] = Field(default=None, gt=0)
    budget_multiplier: float = Field(default=1.0, ge=0.3, le=3.0)
    horizon: Literal["d7", "d30", "ltv"] = "d30"
    max_shift_pct: float = Field(default=0.45, ge=0.05, le=1.0)
    respect_paused: bool = True
    channel_filter: Optional[List[str]] = None
    platform_filter: Optional[List[str]] = None


class OptimizedCampaignAllocation(BaseModel):
    campaign_id: str
    campaign_name: str
    channel: str
    platform: str
    geo: str
    status: CampaignStatus
    current_daily_spend: float
    optimized_daily_spend: float
    delta_spend: float
    delta_pct: float
    current_predicted_revenue: float
    optimized_predicted_revenue: float
    current_roas: float
    optimized_roas: float
    current_marginal_roas: float
    optimized_marginal_roas: float
    curve_points: List[ResponseCurvePoint]


class OptimizationResult(BaseModel):
    horizon: str
    current_total_daily_budget: float
    target_total_daily_budget: float
    current_predicted_daily_revenue: float
    optimized_predicted_daily_revenue: float
    expected_revenue_lift: float
    expected_revenue_lift_pct: float
    current_portfolio_roas: float
    optimized_portfolio_roas: float
    allocations: List[OptimizedCampaignAllocation]


class DecisionItem(BaseModel):
    decision_id: str
    campaign_id: str
    campaign_name: str
    channel: str
    platform: str
    geo: str
    action: DecisionAction
    priority: PriorityLevel
    status: DecisionStatus
    confidence: int = Field(ge=0, le=100)
    current_daily_budget: float
    recommended_daily_budget: float
    budget_delta_pct: float
    current_roas: float
    target_roas: float
    marginal_roas: float
    payback_days: float
    expected_daily_revenue_impact: float
    reasons: List[str]
    anomalies: List[str]


class DecisionActionRequest(BaseModel):
    decision_status: DecisionStatus


class DatasetInfo(BaseModel):
    source_name: str
    is_synthetic: bool
    row_count: int
    campaign_count: int
    date_start: str
    date_end: str
    channels: List[str]
    platforms: List[str]
    geos: List[str]
    warnings: List[str] = Field(default_factory=list)


class DashboardResponse(BaseModel):
    dataset: DatasetInfo
    kpis: PortfolioKPIs
    trends: List[DailyTrendPoint]
    funnel: List[FunnelStage]
    by_channel: List[DimensionBreakdown]
    by_platform: List[DimensionBreakdown]
    by_geo: List[DimensionBreakdown]
    campaigns: List[CampaignSummary]
    decisions: List[DecisionItem]


CampaignDetail.model_rebuild()
