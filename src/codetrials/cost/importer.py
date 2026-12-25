"""Import measured costs and reconcile them with stored estimates.

Estimates from ``CostConfig`` are useful before you have real billing data. Once
you do — token usage exported from a provider, a billing CSV — import it so cost
and ROI reports reflect what you actually spent.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from io import StringIO
from math import isfinite
from pathlib import Path
from typing import cast

from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class CostOverride:
    run_id: str
    cost_usd: float


@dataclass(frozen=True, slots=True)
class ImportResult:
    parsed: int
    applied: int
    missing: tuple[str, ...]


def parse_cost_file(path: Path) -> tuple[CostOverride, ...]:
    """Parse run-id→cost overrides from a JSON or CSV file.

    JSON: ``{"run-id": 0.12}`` or ``[{"run_id": "...", "cost_usd": 0.12}]``.
    CSV: a header with ``run_id`` and ``cost_usd`` columns.
    """
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        return _parse_csv(text)
    return _parse_json(text)


def _parse_json(text: str) -> tuple[CostOverride, ...]:
    raw: object = json.loads(text)
    overrides: list[CostOverride] = []
    if isinstance(raw, dict):
        for run_id, value in cast("dict[str, object]", raw).items():
            cost = _coerce_cost(value)
            if cost is not None:
                overrides.append(CostOverride(run_id=str(run_id), cost_usd=cost))
    elif isinstance(raw, list):
        for entry in cast("list[object]", raw):
            if not isinstance(entry, dict):
                continue
            item = cast("dict[str, object]", entry)
            run_id = item.get("run_id") or item.get("id")
            cost = _coerce_cost(item.get("cost_usd", item.get("cost")))
            if run_id is not None and cost is not None:
                overrides.append(CostOverride(run_id=str(run_id), cost_usd=cost))
    return tuple(overrides)


def _parse_csv(text: str) -> tuple[CostOverride, ...]:
    reader = csv.DictReader(StringIO(text))
    overrides: list[CostOverride] = []
    for row in reader:
        run_id = row.get("run_id") or row.get("id")
        cost = _coerce_cost(row.get("cost_usd") or row.get("cost"))
        if run_id and cost is not None:
            overrides.append(CostOverride(run_id=run_id, cost_usd=cost))
    return tuple(overrides)


def _coerce_cost(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return None
    try:
        price = float(value)
    except (ValueError, OverflowError):
        return None
    return price if isfinite(price) and price >= 0 else None


def apply_cost_overrides(
    history: RunRepository, overrides: tuple[CostOverride, ...]
) -> ImportResult:
    """Write overrides into history, reporting which run IDs were not found."""
    applied = 0
    missing: list[str] = []
    for override in overrides:
        rows = history.set_agent_run_cost(override.run_id, override.cost_usd)
        if rows:
            applied += 1
        else:
            missing.append(override.run_id)
    return ImportResult(parsed=len(overrides), applied=applied, missing=tuple(missing))
