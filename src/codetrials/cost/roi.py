"""Return-on-investment analysis layered on top of cost summaries.

ROI here is deliberately simple and honest: it relates *spend* to *passing
results*. A cheap agent that never passes is not a bargain; an expensive agent
that always passes may be. These are inputs to a human decision, not a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.cost.model import CostBucket, CostReport
from codetrials.cost.model import cost_per_pass as price_per_pass


@dataclass(frozen=True, slots=True)
class ROIEntry:
    key: str
    runs: int
    passed_runs: int
    total_cost_usd: float
    cost_per_pass_usd: float | None
    passes_per_usd: float | None

    @property
    def pass_rate(self) -> float:
        return self.passed_runs / self.runs if self.runs else 0.0


@dataclass(frozen=True, slots=True)
class ROIReport:
    suite_run_id: str
    suite_name: str
    by_agent: tuple[ROIEntry, ...]
    by_task_type: tuple[ROIEntry, ...]

    @property
    def best_value_agent(self) -> str | None:
        ranked = [entry for entry in self.by_agent if entry.cost_per_pass_usd is not None]
        if not ranked:
            return None
        ranked.sort(
            key=lambda entry: (
                entry.cost_per_pass_usd if entry.cost_per_pass_usd is not None else float("inf")
            )
        )
        return ranked[0].key


def analyze_roi(report: CostReport) -> ROIReport:
    """Compute cost-per-pass and passes-per-dollar for each cost bucket."""
    return ROIReport(
        suite_run_id=report.suite_run_id,
        suite_name=report.suite_name,
        by_agent=tuple(_entry(bucket) for bucket in report.by_agent),
        by_task_type=tuple(_entry(bucket) for bucket in report.by_task_type),
    )


def _entry(bucket: CostBucket) -> ROIEntry:
    has_cost = bucket.runs_with_cost == bucket.runs and bucket.total_cost_usd > 0
    cost_per_pass = price_per_pass(
        bucket.total_cost_usd, bucket.passed_runs, bucket.runs_with_cost, bucket.runs
    )
    passes_per_usd = round(bucket.passed_runs / bucket.total_cost_usd, 4) if has_cost else None
    return ROIEntry(
        key=bucket.key,
        runs=bucket.runs,
        passed_runs=bucket.passed_runs,
        total_cost_usd=bucket.total_cost_usd,
        cost_per_pass_usd=cost_per_pass,
        passes_per_usd=passes_per_usd,
    )
