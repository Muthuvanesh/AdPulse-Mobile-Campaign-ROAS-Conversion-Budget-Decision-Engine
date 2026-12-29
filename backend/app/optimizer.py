from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Literal, Tuple
import numpy as np

from .analytics import group_by_campaign
from .models import (
    CampaignStatus,
    DailyCampaignMetric,
    OptimizationRequest,
    OptimizationResult,
    OptimizedCampaignAllocation,
    ResponseCurvePoint,
)


@dataclass
class HillCurveParams:
    campaign_id: str
    r_max: float
    k: float
    alpha: float
    baseline_spend: float
    baseline_revenue: float

    def predict_revenue(self, spend: float) -> float:
        if spend <= 0:
            return 0.0
        s_a = spend**self.alpha
        return float(self.r_max * s_a / (self.k**self.alpha + s_a))

    def marginal_roas(self, spend: float) -> float:
        s = max(spend, 1.0)
        k_a = self.k**self.alpha
        s_a = s**self.alpha
        denom = (k_a + s_a) ** 2
        if denom <= 0:
            return 0.0
        return float(self.r_max * self.alpha * k_a * (s ** (self.alpha - 1.0)) / denom)


def _get_horizon_revenue(row: DailyCampaignMetric, horizon: Literal["d7", "d30", "ltv"]) -> float:
    if horizon == "d7":
        return row.d7_revenue
    if horizon == "ltv":
        return row.predicted_ltv_revenue
    return row.d30_revenue


def fit_hill_curve(
    rows: List[DailyCampaignMetric],
    horizon: Literal["d7", "d30", "ltv"] = "d30",
    current_daily_budget: float | None = None,
) -> HillCurveParams:
    """
    Fit a globally concave Hill saturation curve R(s) = R_max * s^alpha / (K^alpha + s^alpha)
    anchored at the campaign's recent empirical spend/revenue mean.
    """
    sorted_rows = sorted(rows, key=lambda r: r.date)
    recent = sorted_rows[-14:] if len(sorted_rows) >= 14 else sorted_rows

    spends = np.array([max(r.spend, 1.0) for r in recent], dtype=float)
    revs = np.array([max(_get_horizon_revenue(r, horizon), 0.0) for r in recent], dtype=float)

    # Recency weights give more influence to the last 7 days
    n = len(recent)
    weights = np.linspace(0.6, 1.4, n)
    weights /= weights.sum()

    s0 = float(np.sum(weights * spends))
    r0 = float(np.sum(weights * revs))
    if current_daily_budget is not None and current_daily_budget > 0:
        # Use observed spend mean for elasticity anchor, keep budget available externally
        s0 = max(s0, 1.0)

    if r0 <= 0.0:
        return HillCurveParams(
            campaign_id=sorted_rows[0].campaign_id,
            r_max=0.0,
            k=max(s0, 100.0),
            alpha=0.75,
            baseline_spend=s0,
            baseline_revenue=0.0,
        )

    # Grid-search over concave alpha in [0.65, 0.88] and half-saturation ratio K / s0
    best_loss = float("inf")
    best_params = (r0 * 2.0, s0, 0.78)
    roas0 = r0 / s0
    target_roas = sorted_rows[-1].target_roas

    # Empirical prior: campaigns beating target ROAS tend to have higher K headroom;
    # high-spend campaigns below target tend to sit past their inflection point.
    if roas0 >= target_roas * 1.35:
        prior_k_ratio = 2.3
    elif roas0 >= target_roas * 1.1:
        prior_k_ratio = 1.5
    elif roas0 < target_roas * 0.9:
        prior_k_ratio = 0.65
    else:
        prior_k_ratio = 1.0

    for alpha in (0.70, 0.76, 0.82, 0.88):
        for k_ratio in (0.50, 0.75, 1.05, 1.45, 2.05, 2.80):
            k = max(10.0, s0 * k_ratio)
            r_max = r0 * (k**alpha + s0**alpha) / (s0**alpha)
            pred = r_max * (spends**alpha) / (k**alpha + spends**alpha)
            mse = float(np.sum(weights * ((pred - revs) ** 2)))
            reg = 0.03 * (r0**2) * ((k_ratio - prior_k_ratio) ** 2)
            loss = mse + reg
            if loss < best_loss:
                best_loss = loss
                best_params = (r_max, k, alpha)

    return HillCurveParams(
        campaign_id=sorted_rows[0].campaign_id,
        r_max=float(best_params[0]),
        k=float(best_params[1]),
        alpha=float(best_params[2]),
        baseline_spend=round(s0, 2),
        baseline_revenue=round(r0, 2),
    )


def sample_curve_points(curve: HillCurveParams, center_spend: float, points: int = 11) -> List[ResponseCurvePoint]:
    base = max(center_spend, curve.baseline_spend, 100.0)
    grid = np.linspace(base * 0.35, base * 1.85, points)
    result: List[ResponseCurvePoint] = []
    for s in grid:
        spend_val = round(float(s), 2)
        rev = curve.predict_revenue(spend_val)
        result.append(
            ResponseCurvePoint(
                daily_spend=spend_val,
                predicted_revenue=round(rev, 2),
                predicted_roas=round(rev / spend_val, 3) if spend_val > 0 else 0.0,
                marginal_roas=round(curve.marginal_roas(spend_val), 3),
            )
        )
    return result


def _solve_spend_for_lambda(curve: HillCurveParams, low: float, high: float, lam: float) -> float:
    if high <= low:
        return low
    if curve.marginal_roas(low) <= lam:
        return low
    if curve.marginal_roas(high) >= lam:
        return high
    lo, hi = low, high
    for _ in range(42):
        mid = 0.5 * (lo + hi)
        if curve.marginal_roas(mid) > lam:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def optimize_budget_allocation(
    records: List[DailyCampaignMetric],
    req: OptimizationRequest,
    campaign_budgets: Dict[str, float],
    campaign_statuses: Dict[str, CampaignStatus],
) -> OptimizationResult:
    grouped = group_by_campaign(records)
    eligible: List[Tuple[DailyCampaignMetric, HillCurveParams, float, float, float]] = []

    for cid, rows in grouped.items():
        latest = rows[-1]
        if req.channel_filter and latest.channel not in req.channel_filter:
            continue
        if req.platform_filter and latest.platform not in req.platform_filter:
            continue

        status = campaign_statuses.get(cid, latest.status)
        cur_budget = campaign_budgets.get(cid, latest.daily_budget)
        curve = fit_hill_curve(rows, horizon=req.horizon, current_daily_budget=cur_budget)
        cur_spend = max(curve.baseline_spend, 1.0)

        if req.respect_paused and status == CampaignStatus.PAUSED:
            lb = ub = 0.0
        else:
            lb = max(50.0, cur_budget * (1.0 - req.max_shift_pct))
            ub = max(lb, cur_budget * (1.0 + req.max_shift_pct) * max(1.0, req.budget_multiplier))

        eligible.append((latest, curve, cur_budget, lb, ub))

    if not eligible:
        return OptimizationResult(
            horizon=req.horizon,
            current_total_daily_budget=0.0,
            target_total_daily_budget=0.0,
            current_predicted_daily_revenue=0.0,
            optimized_predicted_daily_revenue=0.0,
            expected_revenue_lift=0.0,
            expected_revenue_lift_pct=0.0,
            current_portfolio_roas=0.0,
            optimized_portfolio_roas=0.0,
            allocations=[],
        )

    current_total_budget = sum(item[2] for item in eligible)
    target_total = (
        req.total_daily_budget
        if req.total_daily_budget is not None
        else current_total_budget * req.budget_multiplier
    )

    min_sum = sum(item[3] for item in eligible)
    max_sum = sum(item[4] for item in eligible)
    effective_target = float(np.clip(target_total, min_sum, max_sum))

    # KKT bisection over shadow price lambda = mROAS
    lam_low = 0.0
    lam_high = max(
        [item[1].marginal_roas(max(item[3], 1.0)) for item in eligible if item[4] > 0] + [1.0]
    ) * 1.1

    for _ in range(52):
        lam_mid = 0.5 * (lam_low + lam_high)
        allocated = sum(
            _solve_spend_for_lambda(item[1], item[3], item[4], lam_mid)
            for item in eligible
        )
        if allocated > effective_target:
            lam_low = lam_mid
        else:
            lam_high = lam_mid

    final_lam = 0.5 * (lam_low + lam_high)

    allocations: List[OptimizedCampaignAllocation] = []
    cur_total_rev = 0.0
    opt_total_rev = 0.0

    for latest, curve, cur_budget, lb, ub in eligible:
        opt_spend = round(_solve_spend_for_lambda(curve, lb, ub, final_lam), 2)
        cur_rev = curve.predict_revenue(cur_budget)
        opt_rev = curve.predict_revenue(opt_spend)
        cur_total_rev += cur_rev
        opt_total_rev += opt_rev

        delta = opt_spend - cur_budget
        delta_pct = (delta / cur_budget * 100.0) if cur_budget > 0 else 0.0
        status = campaign_statuses.get(latest.campaign_id, latest.status)

        allocations.append(
            OptimizedCampaignAllocation(
                campaign_id=latest.campaign_id,
                campaign_name=latest.campaign_name,
                channel=latest.channel,
                platform=latest.platform,
                geo=latest.geo,
                status=status,
                current_daily_spend=round(cur_budget, 2),
                optimized_daily_spend=opt_spend,
                delta_spend=round(delta, 2),
                delta_pct=round(delta_pct, 1),
                current_predicted_revenue=round(cur_rev, 2),
                optimized_predicted_revenue=round(opt_rev, 2),
                current_roas=round(cur_rev / cur_budget, 3) if cur_budget > 0 else 0.0,
                optimized_roas=round(opt_rev / opt_spend, 3) if opt_spend > 0 else 0.0,
                current_marginal_roas=round(curve.marginal_roas(cur_budget), 3),
                optimized_marginal_roas=round(curve.marginal_roas(opt_spend), 3) if opt_spend > 0 else 0.0,
                curve_points=sample_curve_points(curve, cur_budget),
            )
        )

    allocations.sort(key=lambda a: abs(a.delta_spend), reverse=True)
    lift = opt_total_rev - cur_total_rev
    lift_pct = (lift / cur_total_rev * 100.0) if cur_total_rev > 0 else 0.0

    return OptimizationResult(
        horizon=req.horizon,
        current_total_daily_budget=round(current_total_budget, 2),
        target_total_daily_budget=round(effective_target, 2),
        current_predicted_daily_revenue=round(cur_total_rev, 2),
        optimized_predicted_daily_revenue=round(opt_total_rev, 2),
        expected_revenue_lift=round(lift, 2),
        expected_revenue_lift_pct=round(lift_pct, 2),
        current_portfolio_roas=round(cur_total_rev / current_total_budget, 3) if current_total_budget > 0 else 0.0,
        optimized_portfolio_roas=round(opt_total_rev / effective_target, 3) if effective_target > 0 else 0.0,
        allocations=allocations,
    )
