from __future__ import annotations

from typing import Dict, List, Tuple

from .analytics import _pct_delta, _safe_div, compute_payback_days, group_by_campaign
from .models import (
    CampaignStatus,
    CampaignSummary,
    DailyCampaignMetric,
    DecisionAction,
    DecisionItem,
    DecisionStatus,
    PriorityLevel,
)
from .optimizer import fit_hill_curve


def evaluate_campaigns_and_decisions(
    records: List[DailyCampaignMetric],
    campaign_budgets: Dict[str, float],
    campaign_statuses: Dict[str, CampaignStatus],
    decision_statuses: Dict[str, DecisionStatus],
) -> Tuple[List[CampaignSummary], List[DecisionItem]]:
    grouped = group_by_campaign(records)
    summaries: List[CampaignSummary] = []
    decisions: List[DecisionItem] = []

    for cid, rows in grouped.items():
        latest = rows[-1]
        status = campaign_statuses.get(cid, latest.status)
        cur_budget = campaign_budgets.get(cid, latest.daily_budget)

        # Split into recent 7 days vs prior baseline
        recent = rows[-7:] if len(rows) >= 7 else rows
        prior = rows[:-7] if len(rows) > 7 else []

        total_spend = sum(r.spend for r in rows)
        imps = sum(r.impressions for r in rows)
        clicks = sum(r.clicks for r in rows)
        installs = sum(r.installs for r in rows)
        trials = sum(r.trials for r in rows)
        conversions = sum(r.conversions for r in rows)
        d1_rev = sum(r.d1_revenue for r in rows)
        d7_rev = sum(r.d7_revenue for r in rows)
        d30_rev = sum(r.d30_revenue for r in rows)
        ltv_rev = sum(r.predicted_ltv_revenue for r in rows)

        rec_spend = sum(r.spend for r in recent)
        rec_imps = sum(r.impressions for r in recent)
        rec_clicks = sum(r.clicks for r in recent)
        rec_conv = sum(r.conversions for r in recent)
        rec_d30 = sum(r.d30_revenue for r in recent)
        avg_daily_spend_7d = rec_spend / len(recent)

        rec_ctr = _safe_div(rec_clicks, rec_imps) * 100.0
        rec_cpa = _safe_div(rec_spend, rec_conv)
        rec_roas = _safe_div(rec_d30, rec_spend)

        if prior:
            pri_spend = sum(r.spend for r in prior)
            pri_imps = sum(r.impressions for r in prior)
            pri_clicks = sum(r.clicks for r in prior)
            pri_conv = sum(r.conversions for r in prior)
            pri_d30 = sum(r.d30_revenue for r in prior)
            pri_ctr = _safe_div(pri_clicks, pri_imps) * 100.0
            pri_cpa = _safe_div(pri_spend, pri_conv)
            pri_roas = _safe_div(pri_d30, pri_spend)
            ctr_delta_pct = _pct_delta(rec_ctr, pri_ctr)
            cpa_delta_pct = _pct_delta(rec_cpa, pri_cpa)
            roas_delta_pct = _pct_delta(rec_roas, pri_roas)
        else:
            ctr_delta_pct = 0.0
            cpa_delta_pct = 0.0
            roas_delta_pct = 0.0

        curve = fit_hill_curve(rows, horizon="d30", current_daily_budget=cur_budget)
        marginal_roas = curve.marginal_roas(cur_budget)
        d30_roas = _safe_div(d30_rev, total_spend)
        d7_roas = _safe_div(d7_rev, total_spend)
        d1_roas = _safe_div(d1_rev, total_spend)
        ltv_roas = _safe_div(ltv_rev, total_spend)
        payback_days = compute_payback_days(total_spend, d7_rev, d30_rev)
        utilization_pct = round(_safe_div(avg_daily_spend_7d, cur_budget) * 100.0, 1)
        target_roas = latest.target_roas

        # Detect anomalies
        anomalies: List[str] = []
        if ctr_delta_pct <= -18.0:
            anomalies.append(f"Creative fatigue: 7d CTR dropped {abs(ctr_delta_pct):.1f}% vs prior baseline")
        if cpa_delta_pct >= 20.0:
            anomalies.append(f"CPA inflation: 7d CPA rose +{cpa_delta_pct:.1f}% vs prior baseline")
        if roas_delta_pct <= -15.0:
            anomalies.append(f"ROAS decay: 7d D30 ROAS fell {abs(roas_delta_pct):.1f}% vs prior baseline")
        if utilization_pct < 72.0 and status == CampaignStatus.ACTIVE:
            anomalies.append(f"Under-pacing: utilizing only {utilization_pct:.0f}% of daily budget cap")

        # Explainable Rule + Marginal Utility Decision Logic
        reasons: List[str] = []
        action = DecisionAction.HOLD
        priority = PriorityLevel.LOW
        rec_budget = cur_budget

        if status == CampaignStatus.PAUSED:
            action = DecisionAction.HOLD
            priority = PriorityLevel.LOW
            rec_budget = 0.0
            reasons.append("Campaign is currently paused; excluded from active budget scaling.")
        elif d30_roas < target_roas * 0.68 and rec_roas < target_roas * 0.72 and payback_days > 65:
            action = DecisionAction.PAUSE
            priority = PriorityLevel.CRITICAL
            rec_budget = 0.0
            reasons.append(
                f"D30 ROAS ({d30_roas:.2f}x) is critically below target ({target_roas:.2f}x) with {payback_days:.0f}d payback."
            )
            reasons.append(
                f"Marginal ROAS ({marginal_roas:.2f}x) indicates negative unit economics; reallocating spend improves portfolio return."
            )
        elif ctr_delta_pct <= -18.0:
            action = DecisionAction.OPTIMIZE_CREATIVE
            priority = PriorityLevel.HIGH
            rec_budget = round(cur_budget * 0.85, 2)
            reasons.append(
                f"Recent 7d CTR fell {abs(ctr_delta_pct):.1f}% while 7d ROAS shifted {roas_delta_pct:+.1f}%."
            )
            reasons.append("Refresh top creative hooks/playables and trim daily cap by 15% until CTR stabilizes.")
        elif cpa_delta_pct >= 20.0 and rec_roas < target_roas:
            action = DecisionAction.CAP_BID
            priority = PriorityLevel.HIGH
            rec_budget = round(cur_budget * 0.80, 2)
            reasons.append(
                f"7d CPA surged +{cpa_delta_pct:.1f}% (now ₹{_safe_div(rec_spend, rec_conv):,.2f}), compressing 7d ROAS to {rec_roas:.2f}x."
            )
            reasons.append("Apply tighter tCPA/tROAS bid cap and reduce daily budget by 20% to curb auction overbidding.")
        elif d30_roas >= target_roas * 1.12 and marginal_roas >= max(0.85, target_roas * 0.78) and utilization_pct >= 85.0:
            scale_factor = 1.30 if marginal_roas >= target_roas * 0.95 else 1.20
            action = DecisionAction.SCALE
            priority = PriorityLevel.HIGH if marginal_roas >= target_roas * 0.95 else PriorityLevel.MEDIUM
            rec_budget = round(cur_budget * scale_factor, 2)
            reasons.append(
                f"Outperforming target ROAS ({d30_roas:.2f}x vs {target_roas:.2f}x target) with fast {payback_days:.0f}d payback."
            )
            reasons.append(
                f"Marginal ROAS at current cap is {marginal_roas:.2f}x — saturation curve shows profitable scale headroom (+{int((scale_factor - 1) * 100)}%)."
            )
        elif marginal_roas < target_roas * 0.85 and cur_budget >= 1800.0:
            action = DecisionAction.REALLOCATE
            priority = PriorityLevel.MEDIUM
            rec_budget = round(cur_budget * 0.78, 2)
            reasons.append(
                f"Blended ROAS ({d30_roas:.2f}x) masks saturation: marginal ROAS on incremental spend is only {marginal_roas:.2f}x (< {target_roas:.2f}x target)."
            )
            reasons.append("Trim 22% of upper-funnel spend and reallocate to high-mROAS campaigns.")
        elif utilization_pct < 72.0:
            action = DecisionAction.CAP_BID
            priority = PriorityLevel.MEDIUM
            rec_budget = round(max(100.0, avg_daily_spend_7d * 1.15), 2)
            reasons.append(
                f"Budget is right-sized down to actual delivery ({utilization_pct:.0f}% utilization) to free trapped budget."
            )
            reasons.append("Loosen bid constraints or expand geo/audience liquidity if profitable.")
        else:
            action = DecisionAction.HOLD
            priority = PriorityLevel.LOW
            rec_budget = cur_budget
            reasons.append(
                f"Performing within healthy guardrails (D30 ROAS {d30_roas:.2f}x vs {target_roas:.2f}x target; mROAS {marginal_roas:.2f}x)."
            )

        # Confidence score based on sample volume (conversions & spend)
        conv_score = min(50, int((conversions / 120.0) * 50))
        spend_score = min(35, int((total_spend / 20000.0) * 35))
        days_score = min(15, int((len(rows) / 30.0) * 15))
        confidence = max(42, min(98, conv_score + spend_score + days_score))

        budget_delta_pct = round(((rec_budget - cur_budget) / cur_budget) * 100.0, 1) if cur_budget > 0 else 0.0
        expected_rev_impact = round(curve.predict_revenue(rec_budget) - curve.predict_revenue(cur_budget), 2)

        decision_id = f"DEC-{cid}"
        d_status = decision_statuses.get(decision_id, DecisionStatus.PENDING)

        summaries.append(
            CampaignSummary(
                campaign_id=cid,
                campaign_name=latest.campaign_name,
                channel=latest.channel,
                platform=latest.platform,
                geo=latest.geo,
                objective=latest.objective,
                status=status,
                current_daily_budget=round(cur_budget, 2),
                recommended_daily_budget=rec_budget,
                avg_daily_spend_7d=round(avg_daily_spend_7d, 2),
                total_spend=round(total_spend, 2),
                impressions=imps,
                clicks=clicks,
                installs=installs,
                trials=trials,
                conversions=conversions,
                d1_revenue=round(d1_rev, 2),
                d7_revenue=round(d7_rev, 2),
                d30_revenue=round(d30_rev, 2),
                predicted_ltv_revenue=round(ltv_rev, 2),
                ctr=round(_safe_div(clicks, imps) * 100.0, 2),
                ipm=round(_safe_div(installs, imps / 1000.0), 2),
                cpi=round(_safe_div(total_spend, installs), 2),
                cpa=round(_safe_div(total_spend, conversions), 2),
                install_to_trial_cvr=round(_safe_div(trials, installs) * 100.0, 2),
                trial_to_paid_cvr=round(_safe_div(conversions, trials) * 100.0, 2),
                d1_roas=round(d1_roas, 3),
                d7_roas=round(d7_roas, 3),
                d30_roas=round(d30_roas, 3),
                ltv_roas=round(ltv_roas, 3),
                target_roas=target_roas,
                marginal_roas=round(marginal_roas, 3),
                payback_days=payback_days,
                budget_utilization_pct=utilization_pct,
                ctr_delta_pct=ctr_delta_pct,
                cpa_delta_pct=cpa_delta_pct,
                roas_delta_pct=roas_delta_pct,
                recommended_action=action,
                confidence=confidence,
            )
        )

        decisions.append(
            DecisionItem(
                decision_id=decision_id,
                campaign_id=cid,
                campaign_name=latest.campaign_name,
                channel=latest.channel,
                platform=latest.platform,
                geo=latest.geo,
                action=action,
                priority=priority,
                status=d_status,
                confidence=confidence,
                current_daily_budget=round(cur_budget, 2),
                recommended_daily_budget=rec_budget,
                budget_delta_pct=budget_delta_pct,
                current_roas=round(d30_roas, 3),
                target_roas=target_roas,
                marginal_roas=round(marginal_roas, 3),
                payback_days=payback_days,
                expected_daily_revenue_impact=expected_rev_impact,
                reasons=reasons,
                anomalies=anomalies,
            )
        )

    priority_rank = {
        PriorityLevel.CRITICAL: 0,
        PriorityLevel.HIGH: 1,
        PriorityLevel.MEDIUM: 2,
        PriorityLevel.LOW: 3,
    }
    summaries.sort(key=lambda s: s.total_spend, reverse=True)
    decisions.sort(key=lambda d: (priority_rank[d.priority], -abs(d.expected_daily_revenue_impact)))
    return summaries, decisions
