from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime
from typing import Any, Dict, List, Tuple
import pandas as pd

from .models import CampaignStatus, DailyCampaignMetric


COLUMN_ALIASES: Dict[str, str] = {
    "day": "date",
    "dt": "date",
    "report_date": "date",
    "camp_id": "campaign_id",
    "id": "campaign_id",
    "campaign": "campaign_name",
    "name": "campaign_name",
    "ad_network": "channel",
    "network": "channel",
    "source": "channel",
    "media_source": "channel",
    "os": "platform",
    "device_os": "platform",
    "country": "geo",
    "region": "geo",
    "market": "geo",
    "budget": "daily_budget",
    "cost": "spend",
    "ad_spend": "spend",
    "imps": "impressions",
    "downloads": "installs",
    "free_trials": "trials",
    "signups": "trials",
    "purchases": "conversions",
    "paid_conversions": "conversions",
    "subscribers": "conversions",
    "revenue_d1": "d1_revenue",
    "rev_d1": "d1_revenue",
    "revenue_d7": "d7_revenue",
    "rev_d7": "d7_revenue",
    "revenue_d30": "d30_revenue",
    "rev_d30": "d30_revenue",
    "revenue": "d30_revenue",
    "ltv_revenue": "predicted_ltv_revenue",
    "roas_target": "target_roas",
}

REQUIRED_BASE_FIELDS = {"date", "campaign_name", "spend"}


def _parse_date(val: Any) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return pd.to_datetime(s).date()


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)) or str(val).strip() == "":
        return default
    return float(str(val).replace("$", "").replace("₹", "").replace("INR", "").replace(",", "").strip())


def _safe_int(val: Any, default: int = 0) -> int:
    return max(0, int(round(_safe_float(val, float(default)))))


def _normalize_dataframe(df: pd.DataFrame) -> Tuple[List[DailyCampaignMetric], List[str]]:
    if df.empty:
        raise ValueError("Uploaded dataset contains 0 rows.")

    renamed_cols = {}
    for col in df.columns:
        key = str(col).strip().lower().replace(" ", "_")
        renamed_cols[col] = COLUMN_ALIASES.get(key, key)
    df = df.rename(columns=renamed_cols)

    missing = [f for f in REQUIRED_BASE_FIELDS if f not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}. "
            "Required at minimum: date, campaign_name (or campaign), and spend (or cost)."
        )

    warnings: List[str] = []
    if "d30_revenue" not in df.columns and "d7_revenue" in df.columns:
        warnings.append("Derived d30_revenue from d7_revenue (1.6x multiplier) because d30_revenue column was absent.")
    if "trials" not in df.columns:
        warnings.append("Derived trials from installs/conversions because trials column was absent.")
    if "predicted_ltv_revenue" not in df.columns:
        warnings.append("Estimated predicted_ltv_revenue from d30_revenue (1.35x multiplier).")

    records: List[DailyCampaignMetric] = []
    for idx, row in df.iterrows():
        try:
            parsed_date = _parse_date(row["date"])
        except Exception as exc:
            raise ValueError(f"Row {idx + 1}: invalid date '{row.get('date')}' ({exc})") from exc

        camp_name = str(row["campaign_name"]).strip()
        if not camp_name:
            raise ValueError(f"Row {idx + 1}: empty campaign_name.")

        camp_id = str(row.get("campaign_id") or f"CMP-{abs(hash(camp_name)) % 9000 + 1000}").strip()
        channel = str(row.get("channel") or "Direct / Unknown").strip()
        platform = str(row.get("platform") or ("iOS" if "ios" in camp_name.lower() else "Android")).strip()
        geo = str(row.get("geo") or "US").strip().upper()
        objective = str(row.get("objective") or "IAP_ROAS").strip().upper()
        spend = max(0.0, _safe_float(row["spend"], 0.0))
        daily_budget = max(spend, _safe_float(row.get("daily_budget"), spend * 1.05))
        impressions = _safe_int(row.get("impressions"), int(spend * 95))
        clicks = _safe_int(row.get("clicks"), max(1, int(impressions * 0.022)))
        installs = _safe_int(row.get("installs"), max(1, int(clicks * 0.24)))
        conversions = _safe_int(row.get("conversions"), max(0, int(installs * 0.07)))
        trials = _safe_int(row.get("trials"), max(conversions, int(installs * 0.22)))

        d30_raw = row.get("d30_revenue")
        d7_raw = row.get("d7_revenue")
        d1_raw = row.get("d1_revenue")
        ltv_raw = row.get("predicted_ltv_revenue")

        if d30_raw is not None and not pd.isna(d30_raw):
            d30_rev = max(0.0, _safe_float(d30_raw))
        elif d7_raw is not None and not pd.isna(d7_raw):
            d30_rev = round(max(0.0, _safe_float(d7_raw)) * 1.6, 2)
        else:
            d30_rev = round(conversions * 42.0, 2)

        d7_rev = max(0.0, _safe_float(d7_raw, round(d30_rev * 0.60, 2)))
        d1_rev = max(0.0, _safe_float(d1_raw, round(d30_rev * 0.28, 2)))
        ltv_rev = max(d30_rev, _safe_float(ltv_raw, round(d30_rev * 1.35, 2)))
        target_roas = max(0.2, _safe_float(row.get("target_roas"), 1.25))

        raw_status = str(row.get("status") or "ACTIVE").strip().upper()
        try:
            status = CampaignStatus(raw_status)
        except ValueError:
            status = CampaignStatus.ACTIVE

        records.append(
            DailyCampaignMetric(
                date=parsed_date,
                campaign_id=camp_id,
                campaign_name=camp_name,
                channel=channel,
                platform=platform,
                geo=geo,
                objective=objective,
                daily_budget=round(daily_budget, 2),
                spend=round(spend, 2),
                impressions=impressions,
                clicks=clicks,
                installs=installs,
                trials=trials,
                conversions=conversions,
                d1_revenue=round(d1_rev, 2),
                d7_revenue=round(d7_rev, 2),
                d30_revenue=round(d30_rev, 2),
                predicted_ltv_revenue=round(ltv_rev, 2),
                target_roas=round(target_roas, 2),
                status=status,
            )
        )

    return records, warnings


def parse_uploaded_file(filename: str, content_bytes: bytes) -> Tuple[List[DailyCampaignMetric], List[str]]:
    lower_name = filename.lower()
    if lower_name.endswith(".json"):
        payload = json.loads(content_bytes.decode("utf-8"))
        if isinstance(payload, dict) and "records" in payload:
            payload = payload["records"]
        if not isinstance(payload, list):
            raise ValueError("JSON payload must be a list of campaign metric objects or {'records': [...]}.")
        df = pd.DataFrame(payload)
        return _normalize_dataframe(df)

    if lower_name.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(content_bytes))
        return _normalize_dataframe(df)

    raise ValueError("Unsupported file format. Please upload a .csv or .json file.")


def export_records_to_csv(records: List[DailyCampaignMetric]) -> str:
    output = io.StringIO()
    if not records:
        return ""
    fieldnames = list(DailyCampaignMetric.model_fields.keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for rec in records:
        d = rec.model_dump()
        d["date"] = rec.date.isoformat()
        d["status"] = rec.status.value
        writer.writerow(d)
    return output.getvalue()
