from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app.data_generator import generate_synthetic_dataset
from app.decision_engine import evaluate_campaigns_and_decisions
from app.ingestion import export_records_to_csv, parse_uploaded_file
from app.main import app
from app.models import DecisionAction, DecisionStatus, OptimizationRequest
from app.optimizer import optimize_budget_allocation


def test_synthetic_dataset_structure():
    records = generate_synthetic_dataset(days=30, seed=42)
    assert len(records) == 14 * 30
    channels = {r.channel for r in records}
    assert {"Apple Search Ads", "Meta Ads", "Google App Campaigns", "TikTok Ads"}.issubset(channels)
    for r in records:
        assert r.spend > 0
        assert r.d1_revenue <= r.d7_revenue <= r.d30_revenue <= r.predicted_ltv_revenue


def test_optimizer_improves_or_preserves_revenue():
    records = generate_synthetic_dataset(days=30, seed=42)
    budgets = {r.campaign_id: r.daily_budget for r in records}
    statuses = {r.campaign_id: r.status for r in records}

    req = OptimizationRequest(budget_multiplier=1.0, horizon="d30", max_shift_pct=0.45)
    result = optimize_budget_allocation(records, req, budgets, statuses)

    assert len(result.allocations) == 14
    assert result.target_total_daily_budget == pytest.approx(result.current_total_daily_budget, rel=1e-2)
    assert result.optimized_predicted_daily_revenue >= result.current_predicted_daily_revenue
    assert result.expected_revenue_lift >= 0


def test_decision_engine_detects_diverse_actions():
    records = generate_synthetic_dataset(days=30, seed=42)
    budgets = {r.campaign_id: r.daily_budget for r in records}
    statuses = {r.campaign_id: r.status for r in records}

    summaries, decisions = evaluate_campaigns_and_decisions(records, budgets, statuses, {})
    assert len(summaries) == 14
    assert len(decisions) == 14

    actions = {d.action for d in decisions}
    assert DecisionAction.SCALE in actions
    assert DecisionAction.PAUSE in actions
    assert DecisionAction.OPTIMIZE_CREATIVE in actions


def test_csv_roundtrip_and_alias_ingestion():
    records = generate_synthetic_dataset(days=10, seed=7)[:40]
    csv_text = export_records_to_csv(records)
    parsed, warnings = parse_uploaded_file("sample.csv", csv_text.encode("utf-8"))
    assert len(parsed) == 40
    assert warnings == []

    # Minimal CSV with aliased columns
    minimal_csv = (
        "day,campaign,ad_network,os,country,cost,downloads,purchases,revenue\n"
        "2026-12-01,Test_App_US,Meta Ads,iOS,US,500,120,18,750\n"
        "2026-12-02,Test_App_US,Meta Ads,iOS,US,520,126,20,810\n"
    )
    parsed_min, min_warnings = parse_uploaded_file("minimal.csv", minimal_csv.encode("utf-8"))
    assert len(parsed_min) == 2
    assert parsed_min[0].spend == 500.0
    assert parsed_min[0].d30_revenue == 750.0
    assert len(min_warnings) >= 1


def test_api_endpoints_and_decision_approval():
    client = TestClient(app)

    res = client.get("/api/health")
    assert res.status_code == 200

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    payload = dash.json()
    assert payload["dataset"]["campaign_count"] == 14
    assert len(payload["trends"]) == 30
    assert len(payload["funnel"]) == 5

    # Approve top decision
    top_decision = payload["decisions"][0]
    act = client.post(
        f"/api/decisions/{top_decision['decision_id']}",
        json={"decision_status": DecisionStatus.APPROVED.value},
    )
    assert act.status_code == 200
    assert act.json()["status"] == DecisionStatus.APPROVED.value

    # Run optimizer
    opt = client.post("/api/optimize", json={"budget_multiplier": 1.15, "horizon": "d30"})
    assert opt.status_code == 200
    assert opt.json()["optimized_predicted_daily_revenue"] > 0

    # Reset back to clean synthetic state
    reset = client.post("/api/dataset/reset-synthetic")
    assert reset.status_code == 200
