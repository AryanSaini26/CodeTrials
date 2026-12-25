"""Safe incident recovery planning.

Incident recovery plans are public-safe recommendations only. They choose a
bucketed option from incident evidence and never execute production mutations.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.attribution import IncidentAttribution
from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.impact import IncidentImpact
from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal

RECOVERY_OPTIONS: tuple[str, ...] = (
    "rollback_release",
    "revert_pr",
    "disable_feature_flag",
    "scale_service",
    "restart_service",
    "patch_forward",
    "restore_config",
    "block_agent_route",
    "tighten_release_gate",
    "manual_escalation",
)


class IncidentRecoveryPlanError(ValueError):
    """Raised when a recovery plan cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentRecoveryPlan:
    recovery_plan_id: str
    incident_id: str
    recommended_option: str
    alternatives: tuple[str, ...]
    requires_confirmation: bool
    requires_approval: bool
    reason_codes: tuple[str, ...]
    steps: tuple[str, ...]
    evidence_hashes: dict[str, str]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "recovery_plan_id": self.recovery_plan_id,
            "incident_id": self.incident_id,
            "recommended_option": self.recommended_option,
            "alternatives": list(self.alternatives),
            "requires_confirmation": self.requires_confirmation,
            "requires_approval": self.requires_approval,
            "reason_codes": list(self.reason_codes),
            "steps": list(self.steps),
            "evidence_hashes": dict(self.evidence_hashes),
            "limitations": list(self.limitations),
        }


def build_recovery_plan(
    signal: IncidentSignal,
    *,
    linkage: IncidentReleaseLinkResult | None = None,
    classification: IncidentFailureClassification | None = None,
    impact: IncidentImpact | None = None,
    attribution: IncidentAttribution | None = None,
) -> IncidentRecoveryPlan:
    categories = set(classification.categories if classification is not None else ())
    primary = classification.primary_category if classification is not None else "unknown"
    categories.add(primary)
    severity = impact.severity_bucket if impact is not None else signal.severity
    reason_codes: list[str] = [f"INCIDENT_SEVERITY_{signal.severity.upper()}"]
    if classification is None:
        reason_codes.append("FAILURE_CLASSIFICATION_MISSING")
    else:
        reason_codes.append(f"FAILURE_MODE_{primary.upper()}")
    if impact is None:
        reason_codes.append("IMPACT_MISSING")
    else:
        reason_codes.append(f"IMPACT_{impact.severity_bucket.upper()}")
    if linkage is None:
        reason_codes.append("RELEASE_LINKAGE_MISSING")
    else:
        reason_codes.append(f"RELEASE_LINKAGE_{linkage.status.upper()}")

    recommended, alternatives, decision_reason = _choose_recovery(
        signal,
        linkage=linkage,
        categories=categories,
        severity=severity,
        attribution=attribution,
    )
    reason_codes.append(decision_reason)
    seed = (
        f"{signal.incident_id}:{recommended}:{','.join(sorted(categories))}:"
        f"{','.join(sorted(reason_codes))}"
    )
    return IncidentRecoveryPlan(
        recovery_plan_id=f"ctrec_{_hash_text(seed)[:16]}",
        incident_id=signal.incident_id,
        recommended_option=recommended,
        alternatives=alternatives,
        requires_confirmation=True,
        requires_approval=True,
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        steps=_steps_for(recommended),
        evidence_hashes=_evidence_hashes(signal, linkage, classification, impact, attribution),
        limitations=(
            "This is a recovery plan only; CodeTrials never executes incident recovery actions.",
            "Actual rollback, deploy, scaling, config, or feature-flag changes require approval.",
        ),
    )


def recovery_plan_to_json(plan: IncidentRecoveryPlan) -> str:
    return json.dumps(plan.to_dict(), indent=2, sort_keys=True) + "\n"


def load_recovery_plan_file(path: Path) -> IncidentRecoveryPlan:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentRecoveryPlanError(f"recovery plan not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentRecoveryPlanError(f"{path} must contain a JSON object")
    return recovery_plan_from_dict(cast(Mapping[str, object], data))


def recovery_plan_from_dict(payload: Mapping[str, object]) -> IncidentRecoveryPlan:
    hashes = payload.get("evidence_hashes", {})
    return IncidentRecoveryPlan(
        recovery_plan_id=str(payload.get("recovery_plan_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        recommended_option=str(payload.get("recommended_option", "manual_escalation")),
        alternatives=tuple(_strings(payload, "alternatives")),
        requires_confirmation=bool(payload.get("requires_confirmation", True)),
        requires_approval=bool(payload.get("requires_approval", True)),
        reason_codes=tuple(_strings(payload, "reason_codes")),
        steps=tuple(_strings(payload, "steps")),
        evidence_hashes={
            str(key): str(value)
            for key, value in cast(dict[object, object], hashes).items()
        }
        if isinstance(hashes, dict)
        else {},
        limitations=tuple(_strings(payload, "limitations")),
    )


def validate_recovery_plan(plan: IncidentRecoveryPlan) -> list[str]:
    problems: list[str] = []
    if not plan.recovery_plan_id.startswith("ctrec_"):
        problems.append("invalid recovery_plan_id")
    if plan.recommended_option not in RECOVERY_OPTIONS:
        problems.append(f"invalid recommended_option: {plan.recommended_option}")
    invalid_alternatives = sorted(set(plan.alternatives).difference(RECOVERY_OPTIONS))
    if invalid_alternatives:
        problems.append(f"invalid alternatives: {', '.join(invalid_alternatives)}")
    if not plan.requires_confirmation:
        problems.append("recovery plan must require confirmation")
    if not plan.requires_approval:
        problems.append("recovery plan must require approval")
    if not plan.steps:
        problems.append("recovery plan has no steps")
    return problems


def explain_recovery_plan(plan: IncidentRecoveryPlan) -> str:
    lines = [
        "# Incident recovery plan",
        "",
        f"Incident: {plan.incident_id}",
        f"Recommended option: {plan.recommended_option}",
        f"Alternatives: {', '.join(plan.alternatives) or 'none'}",
        f"Requires confirmation: {plan.requires_confirmation}",
        f"Requires approval: {plan.requires_approval}",
        f"Reason codes: {', '.join(plan.reason_codes) or 'none'}",
        "",
        "## Steps",
    ]
    lines.extend(f"{index + 1}. {step}" for index, step in enumerate(plan.steps))
    lines.append("")
    lines.append("_CodeTrials never executes recovery actions automatically._")
    lines.append("")
    return "\n".join(lines)


def _choose_recovery(
    signal: IncidentSignal,
    *,
    linkage: IncidentReleaseLinkResult | None,
    categories: set[str],
    severity: str,
    attribution: IncidentAttribution | None,
) -> tuple[str, tuple[str, ...], str]:
    if _insufficient(signal, linkage, attribution):
        return (
            "manual_escalation",
            ("tighten_release_gate",),
            "RECOVERY_MANUAL_ESCALATION_INSUFFICIENT_EVIDENCE",
        )
    if "feature_flag_misconfiguration" in categories:
        return (
            "disable_feature_flag",
            ("rollback_release", "patch_forward", "manual_escalation"),
            "RECOVERY_FEATURE_FLAG_DISABLE_RECOMMENDED",
        )
    if "configuration_regression" in categories:
        return (
            "restore_config",
            ("rollback_release", "manual_escalation"),
            "RECOVERY_CONFIG_RESTORE_RECOMMENDED",
        )
    if "missing_monitor" in categories or "validation_gap" in categories:
        return (
            "tighten_release_gate",
            ("patch_forward", "manual_escalation"),
            "RECOVERY_RELEASE_GATE_TIGHTEN_RECOMMENDED",
        )
    if severity in {"high", "critical"} and _linked_degraded(linkage):
        return (
            "rollback_release",
            ("revert_pr", "patch_forward", "block_agent_route", "manual_escalation"),
            "RECOVERY_ROLLBACK_RELEASE_RECOMMENDED",
        )
    if signal.status == "resolved" or severity == "low":
        return (
            "patch_forward",
            ("tighten_release_gate", "manual_escalation"),
            "RECOVERY_PATCH_FORWARD_SAFE_FIXTURE",
        )
    if "latency_regression" in categories:
        return (
            "scale_service",
            ("restart_service", "patch_forward", "manual_escalation"),
            "RECOVERY_SCALE_SERVICE_RECOMMENDED",
        )
    return (
        "patch_forward",
        ("manual_escalation",),
        "RECOVERY_PATCH_FORWARD_RECOMMENDED",
    )


def _insufficient(
    signal: IncidentSignal,
    linkage: IncidentReleaseLinkResult | None,
    attribution: IncidentAttribution | None,
) -> bool:
    if signal.status == "unknown":
        return True
    if linkage is not None and linkage.status == "insufficient_evidence":
        return True
    return attribution is not None and attribution.classification == "insufficient_evidence"


def _linked_degraded(linkage: IncidentReleaseLinkResult | None) -> bool:
    if linkage is None:
        return False
    if linkage.status != "linked":
        return False
    return any(
        "post_release_outcome" in candidate.evidence_signals
        for candidate in linkage.candidates
        if candidate.decision == "linked"
    )


def _steps_for(option: str) -> tuple[str, ...]:
    if option == "rollback_release":
        return (
            "confirm the linked release and current incident status with the on-call owner",
            "prepare rollback using the approved release rollback path",
            "run release monitors and regression packs after rollback",
        )
    if option == "revert_pr":
        return (
            "open a revert for the linked AI-assisted change",
            "run the release gate and targeted regression pack on the revert",
            "deploy only after explicit approval",
        )
    if option == "disable_feature_flag":
        return (
            "confirm the affected capability is gated by a feature flag",
            "disable the feature flag through the approved operations path",
            "verify incident telemetry buckets return to baseline",
        )
    if option == "scale_service":
        return (
            "scale the affected service through the approved operations path",
            "watch latency and error-rate buckets for recovery",
        )
    if option == "restart_service":
        return (
            "restart the affected service through the approved operations path",
            "watch health and error-rate buckets for recovery",
        )
    if option == "restore_config":
        return (
            "restore the last known-good configuration through the approved path",
            "verify configuration and monitor buckets after restore",
        )
    if option == "block_agent_route":
        return (
            "temporarily block the risky agent route for the affected category",
            "require manual review before re-enabling that route",
        )
    if option == "tighten_release_gate":
        return (
            "add or tighten the missing release gate control",
            "add follow-up validation or monitor coverage before the next release",
        )
    if option == "manual_escalation":
        return (
            "escalate to the service owner and incident commander",
            "collect missing evidence before choosing a mutating recovery action",
        )
    return (
        "prepare a targeted patch forward",
        "run the release gate and incident regression checks",
        "deploy only after explicit approval",
    )


def _evidence_hashes(
    signal: IncidentSignal,
    linkage: IncidentReleaseLinkResult | None,
    classification: IncidentFailureClassification | None,
    impact: IncidentImpact | None,
    attribution: IncidentAttribution | None,
) -> dict[str, str]:
    hashes = {"incident_signal": f"sha256:{_hash_json(signal.to_dict())}"}
    if linkage is not None:
        hashes["release_linkage"] = f"sha256:{_hash_json(linkage.to_dict())}"
    if classification is not None:
        hashes["failure_classification"] = f"sha256:{_hash_json(classification.to_dict())}"
    if impact is not None:
        hashes["impact"] = f"sha256:{_hash_json(impact.to_dict())}"
    if attribution is not None:
        hashes["attribution"] = f"sha256:{_hash_json(attribution.to_dict())}"
    return hashes


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _hash_text(value: str) -> str:
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _hash_json(payload: object) -> str:
    return _hash_text(json.dumps(payload, sort_keys=True, separators=(",", ":")))
