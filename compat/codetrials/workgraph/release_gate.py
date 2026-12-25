"""Release gate integration (Phase 19).

Runs a Release Assurance-style gate against the integrated WorkGraph output. Low-risk graphs pass;
high-risk graphs require approval; missing evidence blocks. The release decision is a bucket and is
bound into the WorkGraph proof.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph
from codetrials.workgraph.integrate import IntegrationVerification
from codetrials.workgraph.simulate import WorkGraphSimulation

_DECISIONS = ("release_allowed", "release_requires_approval", "release_hold", "release_blocked")


@dataclass(frozen=True, slots=True)
class ReleaseGate:
    gate_id: str
    workgraph_id: str
    schema_version: str
    decision: str
    release_risk_bucket: str
    checks: tuple[dict[str, object], ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "gate_id": self.gate_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "decision": self.decision,
            "release_risk_bucket": self.release_risk_bucket,
            "checks": list(self.checks),
            "reason_codes": list(self.reason_codes),
        }


def run_release_gate(
    graph: WorkGraph, integration: IntegrationVerification, simulation: WorkGraphSimulation,
) -> ReleaseGate:
    risk = simulation.estimated_risk_bucket
    checks: list[dict[str, object]] = [
        {"check": "integration_passed",
         "status": "pass" if integration.integration_status == "integration_passed" else "fail"},
        {"check": "risk_within_tolerance",
         "status": "pass" if risk in {"low", "medium"} else "fail"},
        {"check": "release_assurance_evidence",
         "status": "pass" if "workgraph_release_gate_required" in graph.global_guardrails
         or "release_assurance_required" in graph.global_guardrails else "warn"},
    ]
    reason_codes: list[str] = []
    if integration.integration_status == "integration_failed" or risk == "critical":
        decision = "release_blocked"
        reason_codes.append("WORKGRAPH_RELEASE_GATE_BLOCKED")
    elif risk == "high":
        decision = "release_requires_approval"
        reason_codes.append("WORKGRAPH_HIGH_RISK_SCOPE")
    elif any(c["status"] == "warn" for c in checks):
        decision = "release_hold"
    else:
        decision = "release_allowed"

    return ReleaseGate(
        gate_id=make_id("ctwggate", [graph.workgraph_id, decision]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        decision=decision,
        release_risk_bucket=risk,
        checks=tuple(checks),
        reason_codes=tuple(reason_codes),
    )


def explain_release_gate(gate: ReleaseGate) -> str:
    return (
        f"Release gate {gate.gate_id}: {gate.decision} (risk {gate.release_risk_bucket}). "
        f"Reason codes: {', '.join(gate.reason_codes) or 'none'}."
    )


def release_gate_from_dict(raw: dict[str, object]) -> ReleaseGate:
    return ReleaseGate(
        gate_id=str(raw.get("gate_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        decision=str(raw.get("decision", "release_hold")),
        release_risk_bucket=str(raw.get("release_risk_bucket", "unknown")),
        checks=tuple(cast("dict[str, object]", c)
                     for c in cast("list[object]", raw.get("checks", []))
                     if isinstance(c, dict)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
