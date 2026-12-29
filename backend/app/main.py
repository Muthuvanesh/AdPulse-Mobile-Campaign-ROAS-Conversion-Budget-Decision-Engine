from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .analytics import (
    compute_conversion_funnel,
    compute_daily_trends,
    compute_dimension_breakdown,
    compute_portfolio_kpis,
    filter_records,
    group_by_campaign,
)
from .decision_engine import evaluate_campaigns_and_decisions
from .ingestion import export_records_to_csv, parse_uploaded_file
from .models import (
    CampaignDetail,
    CampaignStatus,
    DashboardResponse,
    DatasetInfo,
    DecisionActionRequest,
    DecisionItem,
    DecisionStatus,
    OptimizationRequest,
    OptimizationResult,
)
from .optimizer import fit_hill_curve, optimize_budget_allocation, sample_curve_points
from .store import store

app = FastAPI(
    title="AdPulse Mobile Campaign ROAS, Conversion & Budget Decision Engine",
    version="1.0.0",
    description="Mobile UA ROAS analytics, funnel diagnostics, diminishing-returns budget optimizer, and automated decision engine.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ApplyOptimizationBody(BaseModel):
    allocations: Dict[str, float]


class CampaignUpdateBody(BaseModel):
    daily_budget: float = Field(ge=0)
    status: Optional[CampaignStatus] = None


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok", "service": "adpulse-decision-engine"}


@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard(
    channel: Optional[str] = Query(default=None),
    platform: Optional[str] = Query(default=None),
    geo: Optional[str] = Query(default=None),
    days: Optional[int] = Query(default=None, ge=1, le=365),
) -> DashboardResponse:
    filtered = filter_records(store.records, channel=channel, platform=platform, geo=geo, days=days)
    kpis = compute_portfolio_kpis(filtered, store.campaign_budgets)
    trends = compute_daily_trends(filtered)
    funnel = compute_conversion_funnel(filtered)
    by_channel = compute_dimension_breakdown(filtered, "channel")
    by_platform = compute_dimension_breakdown(filtered, "platform")
    by_geo = compute_dimension_breakdown(filtered, "geo")
    campaigns, decisions = evaluate_campaigns_and_decisions(
        filtered,
        store.campaign_budgets,
        store.campaign_statuses,
        store.decision_statuses,
    )
    return DashboardResponse(
        dataset=store.get_dataset_info(),
        kpis=kpis,
        trends=trends,
        funnel=funnel,
        by_channel=by_channel,
        by_platform=by_platform,
        by_geo=by_geo,
        campaigns=campaigns,
        decisions=decisions,
    )


@app.get("/api/campaigns/{campaign_id}", response_model=CampaignDetail)
def get_campaign_detail(campaign_id: str) -> CampaignDetail:
    grouped = group_by_campaign(store.records)
    if campaign_id not in grouped:
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_id}' not found.")

    rows = grouped[campaign_id]
    summaries, decisions = evaluate_campaigns_and_decisions(
        rows,
        store.campaign_budgets,
        store.campaign_statuses,
        store.decision_statuses,
    )
    summary = summaries[0]
    decision = decisions[0]
    daily_series = compute_daily_trends(rows)
    curve = fit_hill_curve(rows, horizon="d30", current_daily_budget=summary.current_daily_budget)
    curve_points = sample_curve_points(curve, summary.current_daily_budget, points=13)

    return CampaignDetail(
        summary=summary,
        daily_series=daily_series,
        response_curve=curve_points,
        decision=decision,
    )


@app.patch("/api/campaigns/{campaign_id}")
def update_campaign(campaign_id: str, body: CampaignUpdateBody) -> Dict[str, str]:
    try:
        store.update_campaign_budget(campaign_id, body.daily_budget, body.status)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "updated", "campaign_id": campaign_id}


@app.post("/api/optimize", response_model=OptimizationResult)
def run_optimization(req: OptimizationRequest) -> OptimizationResult:
    return optimize_budget_allocation(
        records=store.records,
        req=req,
        campaign_budgets=store.campaign_budgets,
        campaign_statuses=store.campaign_statuses,
    )


@app.post("/api/optimize/apply")
def apply_optimization(body: ApplyOptimizationBody) -> Dict[str, int]:
    store.apply_optimized_budgets(body.allocations)
    return {"updated_campaigns": len(body.allocations)}


@app.post("/api/decisions/{decision_id}", response_model=DecisionItem)
def act_on_decision(decision_id: str, req: DecisionActionRequest) -> DecisionItem:
    _, decisions = evaluate_campaigns_and_decisions(
        store.records,
        store.campaign_budgets,
        store.campaign_statuses,
        store.decision_statuses,
    )
    match = next((d for d in decisions if d.decision_id == decision_id), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Decision '{decision_id}' not found.")

    store.apply_decision(
        decision_id=decision_id,
        campaign_id=match.campaign_id,
        action=match.action,
        recommended_budget=match.recommended_daily_budget,
        new_status=req.decision_status,
    )

    _, updated_decisions = evaluate_campaigns_and_decisions(
        store.records,
        store.campaign_budgets,
        store.campaign_statuses,
        store.decision_statuses,
    )
    updated = next((d for d in updated_decisions if d.decision_id == decision_id), match)
    return updated


@app.post("/api/dataset/upload", response_model=DatasetInfo)
async def upload_dataset(file: UploadFile = File(...)) -> DatasetInfo:
    raw = await file.read()
    try:
        records, warnings = parse_uploaded_file(file.filename or "upload.csv", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse dataset: {exc}") from exc

    return store.set_dataset(
        records=records,
        source_name=file.filename or "Uploaded Dataset",
        is_synthetic=False,
        warnings=warnings,
    )


@app.post("/api/dataset/reset-synthetic", response_model=DatasetInfo)
def reset_synthetic(seed: int = Query(default=42, ge=1, le=99999), days: int = Query(default=30, ge=7, le=90)) -> DatasetInfo:
    return store.load_synthetic(seed=seed, days=days)


@app.get("/api/dataset/template.csv", response_class=PlainTextResponse)
def download_csv_template() -> PlainTextResponse:
    csv_text = export_records_to_csv(store.records)
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="adpulse_mobile_campaigns.csv"'},
    )


_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
