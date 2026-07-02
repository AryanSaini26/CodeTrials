"""AgentOps guardrail planner.

Maps the guardrail profiles selected by a routing decision to the existing CodeTrials subsystems
that enforce them. This is an integration surface — it references PR Firewall, the Execution
Kernel, the Context Firewall, AppSec validation, Release Assurance, and Incident-sensitive
handling; it does not reimplement any of them.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import cast

from codetrials.agentops.router import RoutingDecision

# Guardrail profile -> (subsystem label, existing CodeTrials entry point).
GUARDRAIL_SUBSYSTEMS: dict[str, tuple[str, str]] = {
    "standard": ("Standard checks", "codetrials policy gate"),
    "pr_firewall": ("PR Firewall", "codetrials pr gate"),
    "kernel_required": ("Execution Kernel", "codetrials kernel run"),
    "context_firewall_required": ("Context Firewall", "codetrials context-firewall gate"),
    "appsec_validation_required": ("AppSec Digital Twin validation", "codetrials validation run"),
    "remediation_verification_required": (
        "Verified Remediation Factory", "codetrials remediate verify"),
    "release_assurance_required": (
        "Release Assurance Control Plane", "codetrials release-assurance"),
    "incident_sensitive": ("Incident Forensics", "codetrials incident"),
    "codeowners_approval": ("CODEOWNERS approval", "codetrials owners"),
    "human_required": ("Human review required", "manual review"),
    "shadow_only": ("Shadow mode only", "codetrials agentops shadow"),
    "blocked": ("Blocked", "no execution"),
}


@dataclass(frozen=True, slots=True)
class GuardrailStep:
    profile: str
    subsystem: str
    entry_point: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class GuardrailPlan:
    guardrail_plan_id: str
    task_id: str
    decision: str
    steps: tuple[GuardrailStep, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "guardrail_plan_id": self.guardrail_plan_id,
            "task_id": self.task_id,
            "decision": self.decision,
            "steps": [s.to_dict() for s in self.steps],
        }


def plan_guardrails(decision: RoutingDecision) -> GuardrailPlan:
    profiles = list(decision.required_guardrails)
    if decision.decision == "route_to_human" and "human_required" not in profiles:
        profiles.append("human_required")
    if decision.decision == "route_blocked" and "blocked" not in profiles:
        profiles.append("blocked")
    steps = tuple(
        GuardrailStep(profile, *GUARDRAIL_SUBSYSTEMS.get(profile, ("Unknown guardrail", "n/a")))
        for profile in profiles
    )
    material = f"{decision.task_id}:{':'.join(profiles)}"
    return GuardrailPlan(
        guardrail_plan_id=f"ctguard_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        task_id=decision.task_id,
        decision=decision.decision,
        steps=steps,
    )


def plan_from_dict(raw: dict[str, object]) -> GuardrailPlan:
    steps = tuple(
        GuardrailStep(
            profile=str(s.get("profile", "")),
            subsystem=str(s.get("subsystem", "")),
            entry_point=str(s.get("entry_point", "")),
        )
        for s in cast("list[dict[str, object]]", raw.get("steps", []))
    )
    return GuardrailPlan(
        guardrail_plan_id=str(raw.get("guardrail_plan_id", "")),
        task_id=str(raw.get("task_id", "")),
        decision=str(raw.get("decision", "")),
        steps=steps,
    )


def explain_guardrails(plan: GuardrailPlan) -> str:
    if not plan.steps:
        return f"No guardrails required for {plan.task_id}."
    lines = [f"Guardrail plan for {plan.task_id} ({plan.decision}):"]
    lines.extend(f"- {step.profile}: {step.subsystem} via {step.entry_point}"
                 for step in plan.steps)
    return "\n".join(lines)
