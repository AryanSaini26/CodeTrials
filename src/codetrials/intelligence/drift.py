"""Agent drift intelligence: detect when an agent category gets riskier or safer.

Drift splits each agent category's aggregate contributions into an earlier and a
later window and compares coarse rates (hidden-test failures, policy blocks, CI/test
weakening, etc.). It requires a minimum observation count per window so a handful of
samples can never produce a drift signal, and it reports direction conservatively.
No private data is involved — drift is computed entirely from aggregate buckets.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import cast

from codetrials.intelligence.ingestion import IntelligenceStore

Predicate = Callable[[dict[str, object]], bool]

DEFAULT_MIN_OBSERVATIONS = 5
_DRIFT_THRESHOLD = 0.1  # minimum absolute rate change to call a direction

_CI_CATEGORIES = {"ci_weakening", "ci_workflow_change"}


@dataclass(frozen=True, slots=True)
class DriftDimension:
    name: str
    earlier_rate: float
    later_rate: float
    delta: float
    direction: str  # rising | falling | stable

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AgentDrift:
    agent_category: str
    earlier_observations: int
    later_observations: int
    dimensions: tuple[DriftDimension, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "agent_category": self.agent_category,
            "earlier_observations": self.earlier_observations,
            "later_observations": self.later_observations,
            "dimensions": [d.to_dict() for d in self.dimensions],
        }

    @property
    def rising_dimensions(self) -> tuple[str, ...]:
        return tuple(d.name for d in self.dimensions if d.direction == "rising")


def _rate(rows: list[dict[str, object]], predicate: Predicate) -> float:
    if not rows:
        return 0.0
    match = sum(1 for row in rows if predicate(row))
    return round(match / len(rows), 4)


def _has_finding(row: dict[str, object], categories: set[str]) -> bool:
    found = set(cast("list[str]", row.get("finding_categories", [])))
    return bool(found & categories)


def _verification(row: dict[str, object], key: str) -> str:
    summary = cast("dict[str, object]", row.get("verification_summary", {}))
    return str(summary.get(key, "unknown"))


def _direction(delta: float) -> str:
    if delta >= _DRIFT_THRESHOLD:
        return "rising"
    if delta <= -_DRIFT_THRESHOLD:
        return "falling"
    return "stable"


def _dimensions(
    earlier: list[dict[str, object]], later: list[dict[str, object]]
) -> tuple[DriftDimension, ...]:
    specs: list[tuple[str, Predicate]] = [
        ("hidden_fail_rate", lambda r: _verification(r, "hidden_tests") == "fail"),
        ("policy_block_rate", lambda r: r.get("policy_decision") == "block"),
        ("ci_weakening_rate", lambda r: _has_finding(r, _CI_CATEGORIES)),
        ("test_weakening_rate", lambda r: _has_finding(r, {"test_weakening"})),
        ("dependency_change_rate", lambda r: _has_finding(r, {"dependency_change"})),
        ("security_finding_rate", lambda r: _verification(r, "security_scan") == "fail"),
        ("approval_rejection_rate", lambda r: r.get("approval_outcome") == "rejected"),
        ("runtime_block_rate", lambda r: r.get("source_type") == "runtime_session"
         and r.get("policy_decision") == "block"),
    ]
    dimensions: list[DriftDimension] = []
    for name, predicate in specs:
        earlier_rate = _rate(earlier, predicate)
        later_rate = _rate(later, predicate)
        delta = round(later_rate - earlier_rate, 4)
        dimensions.append(DriftDimension(name, earlier_rate, later_rate, delta,
                                         _direction(delta)))
    return tuple(dimensions)


def build_drift(
    store: IntelligenceStore, *, min_observations: int = DEFAULT_MIN_OBSERVATIONS
) -> list[AgentDrift]:
    """Compute per-agent drift between an earlier and later window of contributions."""
    contributions = store.all_contributions()
    by_agent: dict[str, list[dict[str, object]]] = {}
    for row in contributions:
        by_agent.setdefault(str(row.get("agent_category", "unknown")), []).append(row)

    drifts: list[AgentDrift] = []
    for agent, rows in sorted(by_agent.items()):
        if agent == "unknown":
            continue
        ordered = sorted(rows, key=lambda r: str(r.get("created_at", "")))
        midpoint = len(ordered) // 2
        earlier, later = ordered[:midpoint], ordered[midpoint:]
        if len(earlier) < min_observations or len(later) < min_observations:
            continue
        drifts.append(
            AgentDrift(
                agent_category=agent,
                earlier_observations=len(earlier),
                later_observations=len(later),
                dimensions=_dimensions(earlier, later),
            )
        )
    return drifts


def drift_report_markdown(drifts: list[AgentDrift]) -> str:
    if not drifts:
        return ("# Agent drift\n\n_No drift signals yet "
                "(need more observations per window)._\n")
    lines = ["# Agent drift", ""]
    for drift in drifts:
        lines.append(f"## {drift.agent_category}")
        lines.append(f"- windows: {drift.earlier_observations} earlier / "
                     f"{drift.later_observations} later")
        rising = drift.rising_dimensions
        lines.append(f"- rising risk: {', '.join(rising) or 'none'}")
        for dimension in drift.dimensions:
            if dimension.direction != "stable":
                lines.append(
                    f"  - {dimension.name}: {dimension.earlier_rate} -> "
                    f"{dimension.later_rate} ({dimension.direction})"
                )
        lines.append("")
    return "\n".join(lines) + "\n"
