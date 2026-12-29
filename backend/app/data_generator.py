from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List
import numpy as np

from .models import CampaignStatus, DailyCampaignMetric


# Campaign blueprints calibrated to produce realistic mobile app UA behavior:
# winners with headroom, saturated channels, creative fatigue, and losing pockets.
CAMPAIGN_BLUEPRINTS: List[Dict] = [
    {
        "campaign_id": "CMP-101",
        "campaign_name": "ASA_US_iOS_Brand_Exact",
        "channel": "Apple Search Ads",
        "platform": "iOS",
        "geo": "US",
        "objective": "SUBSCRIPTION_TRIAL",
        "daily_budget": 2400.0,
        "r_max": 18500.0,
        "k": 6200.0,
        "alpha": 0.86,
        "ctr": 0.068,
        "cvr_click_install": 0.42,
        "cvr_install_trial": 0.34,
        "cvr_trial_paid": 0.46,
        "cpm": 22.0,
        "target_roas": 1.35,
        "trend": "winner_headroom",
    },
    {
        "campaign_id": "CMP-102",
        "campaign_name": "Meta_US_iOS_UGC_Workout_v4",
        "channel": "Meta Ads",
        "platform": "iOS",
        "geo": "US",
        "objective": "IAP_ROAS",
        "daily_budget": 3800.0,
        "r_max": 29500.0,
        "k": 9800.0,
        "alpha": 0.85,
        "ctr": 0.024,
        "cvr_click_install": 0.28,
        "cvr_install_trial": 0.26,
        "cvr_trial_paid": 0.41,
        "cpm": 14.5,
        "target_roas": 1.30,
        "trend": "winner_headroom",
    },
    {
        "campaign_id": "CMP-103",
        "campaign_name": "Google_UAC_US_Android_tROAS",
        "channel": "Google App Campaigns",
        "platform": "Android",
        "geo": "US",
        "objective": "IAP_ROAS",
        "daily_budget": 6200.0,
        "r_max": 11400.0,
        "k": 2900.0,
        "alpha": 0.76,
        "ctr": 0.019,
        "cvr_click_install": 0.24,
        "cvr_install_trial": 0.21,
        "cvr_trial_paid": 0.35,
        "cpm": 9.8,
        "target_roas": 1.25,
        "trend": "saturated",
    },
    {
        "campaign_id": "CMP-104",
        "campaign_name": "TikTok_UK_iOS_CreatorHook_v2",
        "channel": "TikTok Ads",
        "platform": "iOS",
        "geo": "UK",
        "objective": "SUBSCRIPTION_TRIAL",
        "daily_budget": 2100.0,
        "r_max": 6400.0,
        "k": 2200.0,
        "alpha": 0.78,
        "ctr": 0.028,
        "cvr_click_install": 0.21,
        "cvr_install_trial": 0.23,
        "cvr_trial_paid": 0.34,
        "cpm": 10.2,
        "target_roas": 1.20,
        "trend": "creative_fatigue",
    },
    {
        "campaign_id": "CMP-105",
        "campaign_name": "Meta_DE_iOS_Lookalike_2pct",
        "channel": "Meta Ads",
        "platform": "iOS",
        "geo": "DE",
        "objective": "SUBSCRIPTION_TRIAL",
        "daily_budget": 1750.0,
        "r_max": 6100.0,
        "k": 2100.0,
        "alpha": 0.80,
        "ctr": 0.021,
        "cvr_click_install": 0.25,
        "cvr_install_trial": 0.24,
        "cvr_trial_paid": 0.39,
        "cpm": 11.4,
        "target_roas": 1.25,
        "trend": "steady",
    },
    {
        "campaign_id": "CMP-106",
        "campaign_name": "ASA_JP_iOS_Category_NonBrand",
        "channel": "Apple Search Ads",
        "platform": "iOS",
        "geo": "JP",
        "objective": "IAP_ROAS",
        "daily_budget": 1900.0,
        "r_max": 13400.0,
        "k": 4800.0,
        "alpha": 0.86,
        "ctr": 0.049,
        "cvr_click_install": 0.36,
        "cvr_install_trial": 0.29,
        "cvr_trial_paid": 0.44,
        "cpm": 18.0,
        "target_roas": 1.35,
        "trend": "winner_headroom",
    },
    {
        "campaign_id": "CMP-107",
        "campaign_name": "Google_UAC_CA_iOS_InstallOpt",
        "channel": "Google App Campaigns",
        "platform": "iOS",
        "geo": "CA",
        "objective": "INSTALL_SCALE",
        "daily_budget": 1600.0,
        "r_max": 4200.0,
        "k": 1500.0,
        "alpha": 0.75,
        "ctr": 0.022,
        "cvr_click_install": 0.26,
        "cvr_install_trial": 0.20,
        "cvr_trial_paid": 0.33,
        "cpm": 12.1,
        "target_roas": 1.15,
        "trend": "cpa_spike",
    },
    {
        "campaign_id": "CMP-108",
        "campaign_name": "AppLovin_US_Android_Playable_v3",
        "channel": "AppLovin",
        "platform": "Android",
        "geo": "US",
        "objective": "IAP_ROAS",
        "daily_budget": 2800.0,
        "r_max": 6800.0,
        "k": 2100.0,
        "alpha": 0.74,
        "ctr": 0.031,
        "cvr_click_install": 0.19,
        "cvr_install_trial": 0.18,
        "cvr_trial_paid": 0.31,
        "cpm": 8.4,
        "target_roas": 1.20,
        "trend": "saturated",
    },
    {
        "campaign_id": "CMP-109",
        "campaign_name": "Unity_BR_Android_RewardedVideo",
        "channel": "Unity Ads",
        "platform": "Android",
        "geo": "BR",
        "objective": "INSTALL_SCALE",
        "daily_budget": 1350.0,
        "r_max": 1350.0,
        "k": 1400.0,
        "alpha": 0.68,
        "ctr": 0.026,
        "cvr_click_install": 0.16,
        "cvr_install_trial": 0.11,
        "cvr_trial_paid": 0.19,
        "cpm": 4.2,
        "target_roas": 1.10,
        "trend": "underperformer",
    },
    {
        "campaign_id": "CMP-110",
        "campaign_name": "TikTok_US_Android_SparkAds_Broad",
        "channel": "TikTok Ads",
        "platform": "Android",
        "geo": "US",
        "objective": "SUBSCRIPTION_TRIAL",
        "daily_budget": 2600.0,
        "r_max": 7600.0,
        "k": 2600.0,
        "alpha": 0.79,
        "ctr": 0.023,
        "cvr_click_install": 0.22,
        "cvr_install_trial": 0.22,
        "cvr_trial_paid": 0.34,
        "cpm": 9.1,
        "target_roas": 1.20,
        "trend": "steady",
    },
    {
        "campaign_id": "CMP-111",
        "campaign_name": "AppLovin_IN_Android_BroadTier1",
        "channel": "AppLovin",
        "platform": "Android",
        "geo": "IN",
        "objective": "INSTALL_SCALE",
        "daily_budget": 950.0,
        "r_max": 900.0,
        "k": 950.0,
        "alpha": 0.66,
        "ctr": 0.029,
        "cvr_click_install": 0.18,
        "cvr_install_trial": 0.09,
        "cvr_trial_paid": 0.16,
        "cpm": 2.9,
        "target_roas": 1.05,
        "trend": "underperformer",
    },
    {
        "campaign_id": "CMP-112",
        "campaign_name": "Meta_UK_Android_Retargeting_7d",
        "channel": "Meta Ads",
        "platform": "Android",
        "geo": "UK",
        "objective": "RETARGETING",
        "daily_budget": 1100.0,
        "r_max": 8900.0,
        "k": 3000.0,
        "alpha": 0.86,
        "ctr": 0.033,
        "cvr_click_install": 0.30,
        "cvr_install_trial": 0.31,
        "cvr_trial_paid": 0.48,
        "cpm": 10.6,
        "target_roas": 1.50,
        "trend": "winner_headroom",
    },
    {
        "campaign_id": "CMP-113",
        "campaign_name": "Google_UAC_DE_Android_Value",
        "channel": "Google App Campaigns",
        "platform": "Android",
        "geo": "DE",
        "objective": "IAP_ROAS",
        "daily_budget": 2050.0,
        "r_max": 6200.0,
        "k": 2150.0,
        "alpha": 0.80,
        "ctr": 0.020,
        "cvr_click_install": 0.25,
        "cvr_install_trial": 0.23,
        "cvr_trial_paid": 0.38,
        "cpm": 9.4,
        "target_roas": 1.25,
        "trend": "steady",
    },
    {
        "campaign_id": "CMP-114",
        "campaign_name": "Unity_JP_iOS_Interstitial_Test",
        "channel": "Unity Ads",
        "platform": "iOS",
        "geo": "JP",
        "objective": "IAP_ROAS",
        "daily_budget": 1200.0,
        "r_max": 3100.0,
        "k": 1350.0,
        "alpha": 0.77,
        "ctr": 0.025,
        "cvr_click_install": 0.20,
        "cvr_install_trial": 0.19,
        "cvr_trial_paid": 0.35,
        "cpm": 11.8,
        "target_roas": 1.20,
        "trend": "under_paced",
    },
]


def _hill_revenue(spend: float, r_max: float, k: float, alpha: float) -> float:
    if spend <= 0:
        return 0.0
    s_a = spend**alpha
    return float(r_max * s_a / (k**alpha + s_a))


def generate_synthetic_dataset(
    days: int = 30,
    end_date: date | None = None,
    seed: int = 42,
) -> List[DailyCampaignMetric]:
    """Generate a deterministic, realistic 30-day multi-channel mobile UA dataset."""
    rng = np.random.default_rng(seed)
    ref_end = end_date or date(2026, 12, 28)
    start_day = ref_end - timedelta(days=days - 1)
    records: List[DailyCampaignMetric] = []

    for bp in CAMPAIGN_BLUEPRINTS:
        for idx in range(days):
            cur_date = start_day + timedelta(days=idx)
            weekday = cur_date.weekday()
            # Weekend uplift for consumer mobile apps (+8% Fri-Sun)
            weekend_factor = 1.08 if weekday >= 4 else 0.97
            trend = bp["trend"]

            # Daily spend pacing around budget
            pacing_noise = float(rng.normal(0.95, 0.06))
            if trend == "under_paced":
                pacing_noise = float(rng.normal(0.62, 0.07))
            elif trend == "winner_headroom":
                pacing_noise = float(rng.normal(0.98, 0.04))

            spend = max(50.0, bp["daily_budget"] * np.clip(pacing_noise * weekend_factor, 0.45, 1.05))

            # Time-varying performance effects over the last 7 days
            is_recent = idx >= days - 7
            ctr_mult = 1.0
            cvr_mult = 1.0
            rev_mult = 1.0
            cpm_mult = 1.0

            if trend == "creative_fatigue" and is_recent:
                decay_progress = (idx - (days - 7) + 1) / 7.0
                ctr_mult = 1.0 - 0.34 * decay_progress
                cvr_mult = 1.0 - 0.14 * decay_progress
                rev_mult = 1.0 - 0.18 * decay_progress
            elif trend == "cpa_spike" and is_recent:
                cpm_mult = 1.28
                cvr_mult = 0.80
                rev_mult = 0.82
            elif trend == "winner_headroom" and is_recent:
                rev_mult = 1.06

            cpm = bp["cpm"] * cpm_mult * float(rng.normal(1.0, 0.04))
            impressions = max(1000, int((spend / max(cpm, 0.5)) * 1000))
            ctr = np.clip(bp["ctr"] * ctr_mult * float(rng.normal(1.0, 0.05)), 0.003, 0.25)
            clicks = max(10, int(impressions * ctr))

            cvr_ci = np.clip(bp["cvr_click_install"] * cvr_mult * float(rng.normal(1.0, 0.05)), 0.02, 0.85)
            installs = max(5, int(clicks * cvr_ci))

            cvr_it = np.clip(bp["cvr_install_trial"] * cvr_mult * float(rng.normal(1.0, 0.05)), 0.02, 0.85)
            trials = max(1, int(installs * cvr_it))

            cvr_tp = np.clip(bp["cvr_trial_paid"] * cvr_mult * float(rng.normal(1.0, 0.05)), 0.03, 0.90)
            conversions = max(1, int(trials * cvr_tp))

            base_d30 = _hill_revenue(spend, bp["r_max"], bp["k"], bp["alpha"])
            d30_rev = max(0.0, base_d30 * rev_mult * float(rng.normal(1.0, 0.05)))
            # Realistic mobile monetization cohort curve: D1 (~28%), D7 (~60%), D30 (100%), LTV90 (~138%)
            d1_rev = round(d30_rev * float(rng.uniform(0.25, 0.32)), 2)
            d7_rev = round(d30_rev * float(rng.uniform(0.56, 0.65)), 2)
            d30_rev = round(d30_rev, 2)
            ltv_rev = round(d30_rev * float(rng.uniform(1.32, 1.46)), 2)

            records.append(
                DailyCampaignMetric(
                    date=cur_date,
                    campaign_id=bp["campaign_id"],
                    campaign_name=bp["campaign_name"],
                    channel=bp["channel"],
                    platform=bp["platform"],
                    geo=bp["geo"],
                    objective=bp["objective"],
                    daily_budget=round(bp["daily_budget"], 2),
                    spend=round(spend, 2),
                    impressions=impressions,
                    clicks=clicks,
                    installs=installs,
                    trials=trials,
                    conversions=conversions,
                    d1_revenue=d1_rev,
                    d7_revenue=d7_rev,
                    d30_revenue=d30_rev,
                    predicted_ltv_revenue=ltv_rev,
                    target_roas=bp["target_roas"],
                    status=CampaignStatus.ACTIVE,
                )
            )

    return records
