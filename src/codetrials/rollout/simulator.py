"""Rollout simulator.

Simulates expanding, restricting, or re-policying agent usage and estimates the bucketed effect on
cost, successful tasks, review burden, and risk. All outputs are labeled estimates; low evidence
lowers confidence. Never claims exact outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import make_id, sum_runs
from codetrials.rollout.cost import dominant_cost_bucket
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow
from codetrials.rollout.reasons import SENSITIVE_GUARDRAIL_PROFILES
from codetrials.rollout.risk import risk_bucket_for

_RANK = {"none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
_BY_RANK = {0: "low", 1: "low", 2: "medium", 3: "high", 4: "critical"}


def _shift(bucket: str, delta: int) -> str:
    rank = max(0, min(4, _RANK.get(bucket, 1) + delta))
    return _BY_RANK.get(rank, "medium")


def _success_bucket(rows: list[EvidenceRow]) -> str:
    runs = sum_runs(rows)
    if runs == 0:
        return "unknown"
    ratio = sum(r.success_count for r in rows) / runs
    if ratio >= 0.75:
        return "high"
    if ratio >= 0.4:
        return "medium"
    return "low"


def _burden_bucket(rows: list[EvidenceRow]) -> str:
    weighted = sum(_RANK.get(r.review_burden_bucket, 0) * max(r.run_count, 1) for r in rows)
    weight = sum(max(r.run_count, 1) for r in rows)
    if weight == 0:
        return "unknown"
    return _BY_RANK.get(min(3, round(weighted / weight)), "medium")


@dataclass(frozen=True, slots=True)
class RolloutSimulation:
    simulation_id: str
    schema_version: str
    action: str
    target_agent: str
    target_team: str
    target_task_category: str
    expected_cost_bucket: str
    expected_successful_task_bucket: str
    expected_review_burden_bucket: str
    expected_risk_bucket: str
    required_guardrails: tuple[str, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "simulation_id": self.simulation_id,
            "schema_version": self.schema_version,
            "action": self.action,
            "target_agent": self.target_agent,
            "target_team": self.target_team,
            "target_task_category": self.target_task_category,
            "expected_cost_bucket": self.expected_cost_bucket,
            "expected_successful_task_bucket": self.expected_successful_task_bucket,
            "expected_review_burden_bucket": self.expected_review_burden_bucket,
            "expected_risk_bucket": self.expected_risk_bucket,
            "required_guardrails": list(self.required_guardrails),
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _confidence(rows: list[EvidenceRow]) -> str:
    runs = sum_runs(rows)
    if runs >= 12 and len(rows) >= 2:
        return "high"
    if runs >= 5:
        return "medium"
    return "low"


def _required_guardrails(rows: list[EvidenceRow]) -> tuple[str, ...]:
    profiles = {r.guardrail_profile for r in rows if r.guardrail_profile != "standard"}
    if any(r.sensitive for r in rows):
        profiles.update(SENSITIVE_GUARDRAIL_PROFILES)
    return tuple(sorted(profiles)) or ("standard",)


def simulate_rollout(
    evidence: CollectedEvidence,
    *,
    action: str,
    agent: str = "",
    team: str = "",
    task_category: str = "",
) -> RolloutSimulation:
    rows = list(evidence.rows)
    if agent:
        rows = [r for r in rows if r.agent_category == agent]
    if team:
        rows = [r for r in rows if r.team_bucket == team]
    if task_category:
        rows = [r for r in rows if r.task_category == task_category]

    base_cost = dominant_cost_bucket(rows) if rows else "unknown"
    base_success = _success_bucket(rows)
    base_burden = _burden_bucket(rows)
    base_risk = risk_bucket_for(rows) if rows else "unknown"

    if action == "expand_agent":
        cost, success, burden, risk = (
            _shift(base_cost, 1), base_success, _shift(base_burden, 1), _shift(base_risk, 1))
    elif action == "restrict_agent":
        cost, success, burden, risk = (
            _shift(base_cost, -1), _shift(base_success, -1),
            _shift(base_burden, -1), _shift(base_risk, -1))
    else:  # apply_policy — expect risk/burden reduction with guardrails
        cost, success, burden, risk = (
            base_cost, base_success, _shift(base_burden, -1), _shift(base_risk, -1))

    return RolloutSimulation(
        simulation_id=make_id("ctsim", [action, agent, team, task_category,
                                        [r.to_dict() for r in rows]]),
        schema_version="1.0",
        action=action,
        target_agent=agent or "all",
        target_team=team or "all",
        target_task_category=task_category or "all",
        expected_cost_bucket=cost,
        expected_successful_task_bucket=success,
        expected_review_burden_bucket=burden,
        expected_risk_bucket=risk,
        required_guardrails=_required_guardrails(rows),
        confidence=_confidence(rows),
        limitations=(
            "All outputs are bucketed estimates based on local evidence for the targeted scope.",
            "Small samples lower confidence; results are directional, not exact predictions.",
        ),
    )


def explain_simulation(sim: RolloutSimulation) -> str:
    return (
        f"Simulation {sim.simulation_id}: {sim.action} for agent={sim.target_agent}, "
        f"team={sim.target_team}, category={sim.target_task_category}. Expected cost "
        f"{sim.expected_cost_bucket}, success {sim.expected_successful_task_bucket}, burden "
        f"{sim.expected_review_burden_bucket}, risk {sim.expected_risk_bucket}. Confidence "
        f"{sim.confidence}."
    )


def simulation_from_dict(raw: dict[str, object]) -> RolloutSimulation:
    return RolloutSimulation(
        simulation_id=str(raw.get("simulation_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        action=str(raw.get("action", "")),
        target_agent=str(raw.get("target_agent", "all")),
        target_team=str(raw.get("target_team", "all")),
        target_task_category=str(raw.get("target_task_category", "all")),
        expected_cost_bucket=str(raw.get("expected_cost_bucket", "unknown")),
        expected_successful_task_bucket=str(raw.get("expected_successful_task_bucket", "unknown")),
        expected_review_burden_bucket=str(raw.get("expected_review_burden_bucket", "unknown")),
        expected_risk_bucket=str(raw.get("expected_risk_bucket", "unknown")),
        required_guardrails=tuple(str(x) for x in cast("list[object]",
                                                       raw.get("required_guardrails", []))),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def simulation_report_html(sim: RolloutSimulation) -> str:
    import html

    guardrails = ", ".join(sim.required_guardrails)
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in sim.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Rollout simulation</title>"
        "</head><body><h1>Rollout simulation</h1>"
        f"<p>Action: <strong>{html.escape(sim.action)}</strong> · Agent: "
        f"{html.escape(sim.target_agent)} · Team: {html.escape(sim.target_team)} · Category: "
        f"{html.escape(sim.target_task_category)}</p>"
        "<table border='1' cellpadding='6'>"
        f"<tr><td>Expected cost</td><td>{html.escape(sim.expected_cost_bucket)}</td></tr>"
        "<tr><td>Expected success</td><td>"
        f"{html.escape(sim.expected_successful_task_bucket)}</td></tr>"
        "<tr><td>Expected review burden</td><td>"
        f"{html.escape(sim.expected_review_burden_bucket)}</td></tr>"
        f"<tr><td>Expected risk</td><td>{html.escape(sim.expected_risk_bucket)}</td></tr>"
        f"<tr><td>Required guardrails</td><td>{html.escape(guardrails)}</td></tr>"
        f"<tr><td>Confidence</td><td>{html.escape(sim.confidence)}</td></tr></table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Bucketed estimates. Directional, not exact predictions.</em></p>"
        "</body></html>\n"
    )
