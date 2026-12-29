export type CampaignStatus = "ACTIVE" | "PAUSED" | "LIMITED";

export type DecisionAction =
  | "SCALE"
  | "REALLOCATE"
  | "OPTIMIZE_CREATIVE"
  | "CAP_BID"
  | "PAUSE"
  | "HOLD";

export type PriorityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type DecisionStatus = "PENDING" | "APPROVED" | "DISMISSED";

export interface DatasetInfo {
  source_name: string;
  is_synthetic: boolean;
  row_count: number;
  campaign_count: number;
  date_start: string;
  date_end: string;
  channels: string[];
  platforms: string[];
  geos: string[];
  warnings: string[];
}

export interface PortfolioKPIs {
  total_spend: number;
  total_daily_budget: number;
  total_impressions: number;
  total_clicks: number;
  total_installs: number;
  total_trials: number;
  total_conversions: number;
  d1_revenue: number;
  d7_revenue: number;
  d30_revenue: number;
  predicted_ltv_revenue: number;
  ctr: number;
  ipm: number;
  cpi: number;
  cpa: number;
  install_to_trial_cvr: number;
  trial_to_paid_cvr: number;
  install_to_paid_cvr: number;
  d1_roas: number;
  d7_roas: number;
  d30_roas: number;
  ltv_roas: number;
  blended_target_roas: number;
  avg_payback_days: number;
  spend_delta_pct: number;
  roas_delta_pct: number;
  cpa_delta_pct: number;
  conversions_delta_pct: number;
}

export interface DailyTrendPoint {
  date: string;
  spend: number;
  installs: number;
  trials: number;
  conversions: number;
  d7_revenue: number;
  d30_revenue: number;
  predicted_ltv_revenue: number;
  d30_roas: number;
  ltv_roas: number;
  cpa: number;
  cpi: number;
}

export interface FunnelStage {
  stage: string;
  count: number;
  conversion_from_prev_pct: number;
  conversion_from_top_pct: number;
  cost_per_unit: number;
}

export interface DimensionBreakdown {
  dimension: string;
  key: string;
  spend: number;
  spend_share_pct: number;
  installs: number;
  trials: number;
  conversions: number;
  d7_revenue: number;
  d30_revenue: number;
  predicted_ltv_revenue: number;
  cpi: number;
  cpa: number;
  d7_roas: number;
  d30_roas: number;
  ltv_roas: number;
  install_to_paid_cvr: number;
  campaigns_count: number;
}

export interface CampaignSummary {
  campaign_id: string;
  campaign_name: string;
  channel: string;
  platform: string;
  geo: string;
  objective: string;
  status: CampaignStatus;
  current_daily_budget: number;
  recommended_daily_budget: number;
  avg_daily_spend_7d: number;
  total_spend: number;
  impressions: number;
  clicks: number;
  installs: number;
  trials: number;
  conversions: number;
  d1_revenue: number;
  d7_revenue: number;
  d30_revenue: number;
  predicted_ltv_revenue: number;
  ctr: number;
  ipm: number;
  cpi: number;
  cpa: number;
  install_to_trial_cvr: number;
  trial_to_paid_cvr: number;
  d1_roas: number;
  d7_roas: number;
  d30_roas: number;
  ltv_roas: number;
  target_roas: number;
  marginal_roas: number;
  payback_days: number;
  budget_utilization_pct: number;
  ctr_delta_pct: number;
  cpa_delta_pct: number;
  roas_delta_pct: number;
  recommended_action: DecisionAction;
  confidence: number;
}

export interface DecisionItem {
  decision_id: string;
  campaign_id: string;
  campaign_name: string;
  channel: string;
  platform: string;
  geo: string;
  action: DecisionAction;
  priority: PriorityLevel;
  status: DecisionStatus;
  confidence: number;
  current_daily_budget: number;
  recommended_daily_budget: number;
  budget_delta_pct: number;
  current_roas: number;
  target_roas: number;
  marginal_roas: number;
  payback_days: number;
  expected_daily_revenue_impact: number;
  reasons: string[];
  anomalies: string[];
}

export interface ResponseCurvePoint {
  daily_spend: number;
  predicted_revenue: number;
  predicted_roas: number;
  marginal_roas: number;
}

export interface CampaignDetail {
  summary: CampaignSummary;
  daily_series: DailyTrendPoint[];
  response_curve: ResponseCurvePoint[];
  decision: DecisionItem;
}

export interface OptimizationRequest {
  total_daily_budget?: number;
  budget_multiplier: number;
  horizon: "d7" | "d30" | "ltv";
  max_shift_pct: number;
  respect_paused: boolean;
  channel_filter?: string[];
  platform_filter?: string[];
}

export interface OptimizedCampaignAllocation {
  campaign_id: string;
  campaign_name: string;
  channel: string;
  platform: string;
  geo: string;
  status: CampaignStatus;
  current_daily_spend: number;
  optimized_daily_spend: number;
  delta_spend: number;
  delta_pct: number;
  current_predicted_revenue: number;
  optimized_predicted_revenue: number;
  current_roas: number;
  optimized_roas: number;
  current_marginal_roas: number;
  optimized_marginal_roas: number;
  curve_points: ResponseCurvePoint[];
}

export interface OptimizationResult {
  horizon: string;
  current_total_daily_budget: number;
  target_total_daily_budget: number;
  current_predicted_daily_revenue: number;
  optimized_predicted_daily_revenue: number;
  expected_revenue_lift: number;
  expected_revenue_lift_pct: number;
  current_portfolio_roas: number;
  optimized_portfolio_roas: number;
  allocations: OptimizedCampaignAllocation[];
}

export interface DashboardResponse {
  dataset: DatasetInfo;
  kpis: PortfolioKPIs;
  trends: DailyTrendPoint[];
  funnel: FunnelStage[];
  by_channel: DimensionBreakdown[];
  by_platform: DimensionBreakdown[];
  by_geo: DimensionBreakdown[];
  campaigns: CampaignSummary[];
  decisions: DecisionItem[];
}
