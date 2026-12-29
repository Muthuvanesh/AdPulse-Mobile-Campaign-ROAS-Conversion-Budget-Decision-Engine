from __future__ import annotations

from threading import RLock
from typing import Dict, List

from .data_generator import generate_synthetic_dataset
from .models import (
    CampaignStatus,
    DailyCampaignMetric,
    DatasetInfo,
    DecisionAction,
    DecisionStatus,
)


class AdPulseStore:
    """Thread-safe workspace state holding the active dataset, budgets, and decision workflow."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.records: List[DailyCampaignMetric] = []
        self.source_name: str = "AdPulse Synthetic 30-Day Mobile Portfolio"
        self.is_synthetic: bool = True
        self.warnings: List[str] = []
        self.campaign_budgets: Dict[str, float] = {}
        self.campaign_statuses: Dict[str, CampaignStatus] = {}
        self.decision_statuses: Dict[str, DecisionStatus] = {}
        self.load_synthetic()

    def load_synthetic(self, seed: int = 42, days: int = 30) -> DatasetInfo:
        with self._lock:
            records = generate_synthetic_dataset(days=days, seed=seed)
            return self.set_dataset(
                records=records,
                source_name=f"AdPulse Synthetic {days}-Day Mobile Portfolio (seed={seed})",
                is_synthetic=True,
                warnings=[],
            )

    def set_dataset(
        self,
        records: List[DailyCampaignMetric],
        source_name: str,
        is_synthetic: bool = False,
        warnings: List[str] | None = None,
    ) -> DatasetInfo:
        with self._lock:
            self.records = sorted(records, key=lambda r: (r.date, r.campaign_id))
            self.source_name = source_name
            self.is_synthetic = is_synthetic
            self.warnings = warnings or []
            self.campaign_budgets = {}
            self.campaign_statuses = {}
            self.decision_statuses = {}
            for r in self.records:
                self.campaign_budgets[r.campaign_id] = r.daily_budget
                self.campaign_statuses[r.campaign_id] = r.status
            return self.get_dataset_info()

    def get_dataset_info(self) -> DatasetInfo:
        with self._lock:
            if not self.records:
                return DatasetInfo(
                    source_name=self.source_name,
                    is_synthetic=self.is_synthetic,
                    row_count=0,
                    campaign_count=0,
                    date_start="",
                    date_end="",
                    channels=[],
                    platforms=[],
                    geos=[],
                    warnings=self.warnings,
                )
            dates = sorted({r.date for r in self.records})
            return DatasetInfo(
                source_name=self.source_name,
                is_synthetic=self.is_synthetic,
                row_count=len(self.records),
                campaign_count=len({r.campaign_id for r in self.records}),
                date_start=dates[0].isoformat(),
                date_end=dates[-1].isoformat(),
                channels=sorted({r.channel for r in self.records}),
                platforms=sorted({r.platform for r in self.records}),
                geos=sorted({r.geo for r in self.records}),
                warnings=self.warnings,
            )

    def apply_decision(
        self,
        decision_id: str,
        campaign_id: str,
        action: DecisionAction,
        recommended_budget: float,
        new_status: DecisionStatus,
    ) -> None:
        with self._lock:
            self.decision_statuses[decision_id] = new_status
            if new_status == DecisionStatus.APPROVED:
                if action == DecisionAction.PAUSE:
                    self.campaign_statuses[campaign_id] = CampaignStatus.PAUSED
                    self.campaign_budgets[campaign_id] = 0.0
                else:
                    self.campaign_statuses[campaign_id] = CampaignStatus.ACTIVE
                    self.campaign_budgets[campaign_id] = round(recommended_budget, 2)

    def apply_optimized_budgets(self, allocations: Dict[str, float]) -> None:
        with self._lock:
            for cid, budget in allocations.items():
                if budget <= 0:
                    self.campaign_statuses[cid] = CampaignStatus.PAUSED
                    self.campaign_budgets[cid] = 0.0
                else:
                    self.campaign_statuses[cid] = CampaignStatus.ACTIVE
                    self.campaign_budgets[cid] = round(budget, 2)

    def update_campaign_budget(self, campaign_id: str, daily_budget: float, status: CampaignStatus | None = None) -> None:
        with self._lock:
            if campaign_id not in self.campaign_budgets:
                raise KeyError(f"Campaign '{campaign_id}' not found.")
            self.campaign_budgets[campaign_id] = round(max(0.0, daily_budget), 2)
            if status is not None:
                self.campaign_statuses[campaign_id] = status
            elif daily_budget == 0:
                self.campaign_statuses[campaign_id] = CampaignStatus.PAUSED
            else:
                self.campaign_statuses[campaign_id] = CampaignStatus.ACTIVE


store = AdPulseStore()
