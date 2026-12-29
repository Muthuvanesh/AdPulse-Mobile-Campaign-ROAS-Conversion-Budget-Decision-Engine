from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Tuple
import numpy as np

from .models import (
    CampaignStatus,
    CampaignSummary,
    DailyCampaignMetric,
    DailyTrendPoint,
    DimensionBreakdown,
    FunnelStage,
    PortfolioKPIs,
)


def _safe_div(num: float, den: float) -> float:
    return float(num / den) if den and den > 0 else 0.0


def _pct_delta(recent: float, prior: float) -> float:
    if prior <= 0:
        return 0.0
    return round(((recent - prior) / prior) * 100.0, 2)


def compute_payback_days(spend: float, d7_rev: float, d30_rev: float) -> float:
    """Estimate CAC payback window in days from realized D7 and D30 revenue curve."""
    if spend <= 0:
        return 0.0
    if d7_rev >= spend and d7_rev > 0:
        return round(max(1.0, 7.0 * (spend / d7_rev)), 1)
    if d30_rev >= spend and d30_rev > d7_rev:
        progress = (spend - d7_rev) / max(d30_rev - d7_rev, 1e-6)
        return round(7.0 + 23.0 * progress, 1)
    if d30_rev <= 0:
        return 180.0
    # Extrapolate beyond day 30 at decaying daily monetization rate
    daily_tail_rate = max((d30_rev - d7_rev) / 23.0, d30_rev / 45.0)
    extra_days = (spend - d30_rev) / max(daily_tail_rate, 1e-6)
    return round(min(180.0, 30.0 + extra_days), 1)


def filter_records(
    records: List[DailyCampaignMetric],
    channel: Optional[str] = None,
    platform: Optional[str] = None,
    geo: Optional[str] = None,
    days: Optional[int] = None,
) -> List[DailyCampaignMetric]:
    if not records:
        return []
    max_date = max(r.date for r in records)
    filtered = records
    if days is not None and days > 0:
        from datetime import timedelta

        cutoff = max_date - timedelta(days=days - 1)
        filtered = [r for r in filtered if r.date >= cutoff]
    if channel and channel != "ALL":
        filtered = [r for r in filtered if r.channel == channel]
    if platform and platform != "ALL":
        filtered = [r for r in filtered if r.platform == platform]
    if geo and geo != "ALL":
        filtered = [r for r in filtered if r.geo == geo]
    return filtered


def compute_portfolio_kpis(
    records: List[DailyCampaignMetric],
    campaign_budgets: Dict[str, float],
) -> PortfolioKPIs:
    if not records:
        return PortfolioKPIs(
            total_spend=0,
            total_daily_budget=0,
            total_impressions=0,
            total_clicks=0,
            total_installs=0,
            total_trials=0,
            total_conversions=0,
            d1_revenue=0,
            d7_revenue=0,
            d30_revenue=0,
            predicted_ltv_revenue=0,
            ctr=0,
            ipm=0,
            cpi=0,
            cpa=0,
            install_to_trial_cvr=0,
            trial_to_paid_cvr=0,
            install_to_paid_cvr=0,
            d1_roas=0,
            d7_roas=0,
            d30_roas=0,
            ltv_roas=0,
            blended_target_roas=1.25,
            avg_payback_days=0,
            spend_delta_pct=0,
            roas_delta_pct=0,
            cpa_delta_pct=0,
            conversions_delta_pct=0,
        )

    total_spend = sum(r.spend for r in records)
    total_impressions = sum(r.impressions for r in records)
    total_clicks = sum(r.clicks for r in records)
    total_installs = sum(r.installs for r in records)
    total_trials = sum(r.trials for r in records)
    total_conversions = sum(r.conversions for r in records)
    d1_rev = sum(r.d1_revenue for r in records)
    d7_rev = sum(r.d7_revenue for r in records)
    d30_rev = sum(r.d30_revenue for r in records)
    ltv_rev = sum(r.predicted_ltv_revenue for r in records)

    # Current active daily budget across unique campaigns in selection
    seen_campaigns = {r.campaign_id: r for r in records}
    total_daily_budget = sum(
        campaign_budgets.get(cid, r.daily_budget) for cid, r in seen_campaigns.items()
    )
    blended_target = (
        sum(r.target_roas * r.spend for r in records) / total_spend
        if total_spend > 0
        else 1.25
    )

    # Period-over-period delta: recent 7 days vs prior 7 days (or split halfway)
    dates = sorted({r.date for r in records})
    if len(dates) >= 6:
        mid = max(1, len(dates) - min(7, len(dates) // 2))
        recent_dates = set(dates[mid:])
        prior_dates = set(dates[max(0, mid - len(recent_dates)) : mid])
        rec_rows = [r for r in records if r.date in recent_dates]
        pri_rows = [r for r in records if r.date in prior_dates]
    else:
        rec_rows, pri_rows = records, []

    rec_spend = sum(r.spend for r in rec_rows)
    pri_spend = sum(r.spend for r in pri_rows)
    rec_conv = sum(r.conversions for r in rec_rows)
    pri_conv = sum(r.conversions for r in pri_rows)
    rec_roas = _safe_div(sum(r.d30_revenue for r in rec_rows), rec_spend)
    pri_roas = _safe_div(sum(r.d30_revenue for r in pri_rows), pri_spend)
    rec_cpa = _safe_div(rec_spend, rec_conv)
    pri_cpa = _safe_div(pri_spend, pri_conv)

    return PortfolioKPIs(
        total_spend=round(total_spend, 2),
        total_daily_budget=round(total_daily_budget, 2),
        total_impressions=total_impressions,
        total_clicks=total_clicks,
        total_installs=total_installs,
        total_trials=total_trials,
        total_conversions=total_conversions,
        d1_revenue=round(d1_rev, 2),
        d7_revenue=round(d7_rev, 2),
        d30_revenue=round(d30_rev, 2),
        predicted_ltv_revenue=round(ltv_rev, 2),
        ctr=round(_safe_div(total_clicks, total_impressions) * 100.0, 2),
        ipm=round(_safe_div(total_installs, total_impressions / 1000.0), 2),
        cpi=round(_safe_div(total_spend, total_installs), 2),
        cpa=round(_safe_div(total_spend, total_conversions), 2),
        install_to_trial_cvr=round(_safe_div(total_trials, total_installs) * 100.0, 2),
        trial_to_paid_cvr=round(_safe_div(total_conversions, total_trials) * 100.0, 2),
        install_to_paid_cvr=round(_safe_div(total_conversions, total_installs) * 100.0, 2),
        d1_roas=round(_safe_div(d1_rev, total_spend), 3),
        d7_roas=round(_safe_div(d7_rev, total_spend), 3),
        d30_roas=round(_safe_div(d30_rev, total_spend), 3),
        ltv_roas=round(_safe_div(ltv_rev, total_spend), 3),
        blended_target_roas=round(blended_target, 3),
        avg_payback_days=compute_payback_days(total_spend, d7_rev, d30_rev),
        spend_delta_pct=_pct_delta(rec_spend / max(len(recent_dates) if len(dates) >= 6 else 1, 1), pri_spend / max(len(prior_dates) if pri_rows else 1, 1)) if pri_rows else 0.0,
        roas_delta_pct=_pct_delta(rec_roas, pri_roas) if pri_rows else 0.0,
        cpa_delta_pct=_pct_delta(rec_cpa, pri_cpa) if pri_rows else 0.0,
        conversions_delta_pct=_pct_delta(rec_conv / max(len(recent_dates) if len(dates) >= 6 else 1, 1), pri_conv / max(len(prior_dates) if pri_rows else 1, 1)) if pri_rows else 0.0,
    )


def compute_daily_trends(records: List[DailyCampaignMetric]) -> List[DailyTrendPoint]:
    by_day: Dict[str, List[DailyCampaignMetric]] = defaultdict(list)
    for r in records:
        by_day[r.date.isoformat()].append(r)

    points: List[DailyTrendPoint] = []
    for dt in sorted(by_day.keys()):
        rows = by_day[dt]
        spend = sum(r.spend for r in rows)
        installs = sum(r.installs for r in rows)
        trials = sum(r.trials for r in rows)
        conversions = sum(r.conversions for r in rows)
        d7_rev = sum(r.d7_revenue for r in rows)
        d30_rev = sum(r.d30_revenue for r in rows)
        ltv_rev = sum(r.predicted_ltv_revenue for r in rows)
        points.append(
            DailyTrendPoint(
                date=dt,
                spend=round(spend, 2),
                installs=installs,
                trials=trials,
                conversions=conversions,
                d7_revenue=round(d7_rev, 2),
                d30_revenue=round(d30_rev, 2),
                predicted_ltv_revenue=round(ltv_rev, 2),
                d30_roas=round(_safe_div(d30_rev, spend), 3),
                ltv_roas=round(_safe_div(ltv_rev, spend), 3),
                cpa=round(_safe_div(spend, conversions), 2),
                cpi=round(_safe_div(spend, installs), 2),
            )
        )
    return points


def compute_conversion_funnel(records: List[DailyCampaignMetric]) -> List[FunnelStage]:
    total_spend = sum(r.spend for r in records)
    imps = sum(r.impressions for r in records)
    clicks = sum(r.clicks for r in records)
    installs = sum(r.installs for r in records)
    trials = sum(r.trials for r in records)
    paid = sum(r.conversions for r in records)

    stages_raw = [
        ("Impressions", imps, imps),
        ("Clicks", clicks, imps),
        ("Installs", installs, clicks),
        ("Trials", trials, installs),
        ("Paid Conversions", paid, trials),
    ]
    funnel: List[FunnelStage] = []
    for name, count, prev in stages_raw:
        funnel.append(
            FunnelStage(
                stage=name,
                count=count,
                conversion_from_prev_pct=round(_safe_div(count, prev) * 100.0, 2) if prev > 0 else 100.0,
                conversion_from_top_pct=round(_safe_div(count, imps) * 100.0, 3) if imps > 0 else 0.0,
                cost_per_unit=round(_safe_div(total_spend, count), 4 if name == "Impressions" else 2),
            )
        )
    return funnel


def compute_dimension_breakdown(
    records: List[DailyCampaignMetric],
    dimension: str,
) -> List[DimensionBreakdown]:
    groups: Dict[str, List[DailyCampaignMetric]] = defaultdict(list)
    for r in records:
        key = getattr(r, dimension)
        groups[key].append(r)

    total_spend = sum(r.spend for r in records)
    results: List[DimensionBreakdown] = []
    for key, rows in groups.items():
        spend = sum(r.spend for r in rows)
        installs = sum(r.installs for r in rows)
        trials = sum(r.trials for r in rows)
        conversions = sum(r.conversions for r in rows)
        d7_rev = sum(r.d7_revenue for r in rows)
        d30_rev = sum(r.d30_revenue for r in rows)
        ltv_rev = sum(r.predicted_ltv_revenue for r in rows)
        results.append(
            DimensionBreakdown(
                dimension=dimension,
                key=key,
                spend=round(spend, 2),
                spend_share_pct=round(_safe_div(spend, total_spend) * 100.0, 1),
                installs=installs,
                trials=trials,
                conversions=conversions,
                d7_revenue=round(d7_rev, 2),
                d30_revenue=round(d30_rev, 2),
                predicted_ltv_revenue=round(ltv_rev, 2),
                cpi=round(_safe_div(spend, installs), 2),
                cpa=round(_safe_div(spend, conversions), 2),
                d7_roas=round(_safe_div(d7_rev, spend), 3),
                d30_roas=round(_safe_div(d30_rev, spend), 3),
                ltv_roas=round(_safe_div(ltv_rev, spend), 3),
                install_to_paid_cvr=round(_safe_div(conversions, installs) * 100.0, 2),
                campaigns_count=len({r.campaign_id for r in rows}),
            )
        )
    results.sort(key=lambda x: x.spend, reverse=True)
    return results


def group_by_campaign(records: List[DailyCampaignMetric]) -> Dict[str, List[DailyCampaignMetric]]:
    grouped: Dict[str, List[DailyCampaignMetric]] = defaultdict(list)
    for r in records:
        grouped[r.campaign_id].append(r)
    for cid in grouped:
        grouped[cid].sort(key=lambda r: r.date)
    return grouped
