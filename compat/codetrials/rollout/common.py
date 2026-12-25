"""Shared helpers for rollout analyses: bucketing, ids, and public-safe grouping."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from typing import cast

from codetrials.rollout.evidence import EvidenceRow

_COUNT_LOW = 3
_COUNT_HIGH = 10


def count_bucket(n: int, *, low: int = _COUNT_LOW, high: int = _COUNT_HIGH) -> str:
    """Bucket a raw count into low/medium/high (never expose the raw number)."""
    if n <= 0:
        return "none"
    if n < low:
        return "low"
    if n < high:
        return "medium"
    return "high"


def rate_bucket(numerator: int, denominator: int) -> str:
    """Bucket a rate into low/medium/high (below 0.4 / 0.4-0.75 / above)."""
    if denominator <= 0:
        return "unknown"
    ratio = numerator / denominator
    if ratio < 0.4:
        return "low"
    if ratio < 0.75:
        return "medium"
    return "high"


def worst_bucket(buckets: Iterable[str]) -> str:
    order = {"none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    values = list(buckets)
    if not values:
        return "unknown"
    return max(values, key=lambda b: order.get(b, 0))


def make_id(prefix: str, payload: object) -> str:
    seed = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()[:12]
    return f"{prefix}_{seed}"


def group_by_agent(rows: Iterable[EvidenceRow]) -> dict[str, list[EvidenceRow]]:
    out: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        out.setdefault(row.agent_category, []).append(row)
    return out


def group_by_category(rows: Iterable[EvidenceRow]) -> dict[str, list[EvidenceRow]]:
    out: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        out.setdefault(row.task_category, []).append(row)
    return out


def group_by_team(rows: Iterable[EvidenceRow]) -> dict[str, list[EvidenceRow]]:
    out: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        out.setdefault(row.team_bucket, []).append(row)
    return out


def group_by_pair(rows: Iterable[EvidenceRow]) -> dict[tuple[str, str], list[EvidenceRow]]:
    out: dict[tuple[str, str], list[EvidenceRow]] = {}
    for row in rows:
        out.setdefault((row.agent_category, row.task_category), []).append(row)
    return out


def sum_runs(rows: Iterable[EvidenceRow]) -> int:
    return sum(r.run_count for r in rows)


def sum_success(rows: Iterable[EvidenceRow]) -> int:
    return sum(r.success_count for r in rows)


def confidence_from_evidence(rows: list[EvidenceRow]) -> str:
    total = sum_runs(rows)
    if total <= 0 or not rows:
        return "low"
    if total >= 20 and len(rows) >= 4:
        return "high"
    if total >= 8:
        return "medium"
    return "low"


def dict_int(raw: object) -> dict[str, int]:
    if not isinstance(raw, dict):
        return {}
    return {str(k): int(cast("int", v)) for k, v in cast("dict[str, object]", raw).items()}
