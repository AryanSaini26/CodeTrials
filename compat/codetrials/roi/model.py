"""A transparent ROI calculator for justifying CodeTrials.

Every output is derived from explicit, editable assumptions — it is a worksheet,
not a guarantee.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

import yaml


@dataclass(frozen=True, slots=True)
class ROIInputs:
    developer_hourly_cost: float = 80.0
    average_review_time_minutes: float = 20.0
    agent_prs_per_month: float = 40.0
    manual_prs_replaced: float = 20.0
    failure_review_penalty_minutes: float = 30.0
    security_incident_cost_estimate: float = 5000.0
    agent_cost_per_month: float = 200.0
    codetrials_cost_per_month: float = 299.0
    # Optional signals from a real run (0-1 rates).
    blocked_rate: float = 0.1
    security_finding_rate: float = 0.1


@dataclass(frozen=True, slots=True)
class ROIOutputs:
    estimated_time_saved_hours: float
    estimated_review_cost: float
    cost_per_trusted_pr: float
    wasted_agent_spend: float
    risk_reduction_summary: str
    payback_period_months: float | None
    note: str


def calculate_roi(inputs: ROIInputs) -> ROIOutputs:
    """Compute ROI estimates from assumptions."""
    review_hours = inputs.agent_prs_per_month * inputs.average_review_time_minutes / 60.0
    time_saved_hours = round(
        inputs.manual_prs_replaced * inputs.average_review_time_minutes / 60.0, 1
    )
    review_cost = round(review_hours * inputs.developer_hourly_cost, 2)
    trusted_prs = max(1.0, inputs.agent_prs_per_month * (1 - inputs.blocked_rate))
    cost_per_trusted = round(
        (inputs.agent_cost_per_month + inputs.codetrials_cost_per_month) / trusted_prs, 2
    )
    wasted = round(inputs.agent_cost_per_month * inputs.blocked_rate, 2)
    monthly_value = time_saved_hours * inputs.developer_hourly_cost
    payback = (
        round(inputs.codetrials_cost_per_month / monthly_value, 2)
        if monthly_value > 0
        else None
    )
    risk = (
        f"{inputs.security_finding_rate:.0%} of evaluations surfaced a security finding; "
        f"blocking those avoids an estimated ${inputs.security_incident_cost_estimate:,.0f} "
        "per prevented incident."
    )
    return ROIOutputs(
        estimated_time_saved_hours=time_saved_hours,
        estimated_review_cost=review_cost,
        cost_per_trusted_pr=cost_per_trusted,
        wasted_agent_spend=wasted,
        risk_reduction_summary=risk,
        payback_period_months=payback,
        note="All figures are estimates based on the assumptions above, not guarantees.",
    )


def worksheet_template() -> str:
    """Return an editable ROI worksheet YAML."""
    return (
        "# CodeTrials ROI worksheet — edit these assumptions, then run:\n"
        "#   codetrials roi calculate latest --worksheet codetrials.roi.yaml\n"
        + yaml.safe_dump(asdict(ROIInputs()), sort_keys=False)
    )


def load_inputs(path: Path) -> ROIInputs:
    """Load ROI inputs from a worksheet YAML, falling back to defaults."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return ROIInputs()
    data = cast("dict[str, object]", raw)
    defaults = asdict(ROIInputs())
    merged = {key: _num(data.get(key, value), value) for key, value in defaults.items()}
    return ROIInputs(**merged)  # type: ignore[arg-type]


def _num(value: object, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, int | float):
        return float(value)
    return default
