"""Fixture-first incident recovery verification."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.impact import IncidentImpact
from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery import IncidentRecoveryPlan

RECOVERY_VERIFICATION_STATUSES: tuple[str, ...] = ("verified", "not_verified", "unknown")


class IncidentRecoveryVerificationError(ValueError):
    """Raised when recovery verification cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentRecoveryVerification:
    recovery_verification_id: str
    incident_id: str
    status: str
    decision: str
    recovered: bool
    blocking: bool
    verification_signals: tuple[str, ...]
    blocking_reasons: tuple[str, ...]
    evidence_hashes: dict[str, str]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "recovery_verification_id": self.recovery_verification_id,
            "incident_id": self.incident_id,
            "status": self.status,
            "decision": self.decision,
            "recovered": self.recovered,
            "blocking": self.blocking,
            "verification_signals": list(self.verification_signals),
            "blocking_reasons": list(self.blocking_reasons),
            "evidence_hashes": dict(self.evidence_hashes),
            "limitations": list(self.limitations),
        }


def verify_recovery(
    signal: IncidentSignal,
    *,
    plan: IncidentRecoveryPlan | None = None,
    linkage: IncidentReleaseLinkResult | None = None,
    classification: IncidentFailureClassification | None = None,
    impact: IncidentImpact | None = None,
) -> IncidentRecoveryVerification:
    signals: list[str] = []
    blocking_reasons: list[str] = []
    if plan is None:
        blocking_reasons.append("RECOVERY_PLAN_MISSING")
    else:
        signals.append(f"recovery_option:{plan.recommended_option}")
    if linkage is not None and linkage.status == "linked":
        signals.append("release_linkage_verified")
    if classification is not None and classification.primary_category != "unknown":
        signals.append(f"failure_mode:{classification.primary_category}")
    if impact is not None:
        signals.append(f"impact:{impact.severity_bucket}")

    if _regression_still_failing(signal, classification, plan):
        status = "not_verified"
        decision = "incident_unresolved"
        recovered = False
        blocking = True
        blocking_reasons.append("REGRESSION_STILL_FAILING")
    elif _fixture_verified(signal, plan, linkage, classification):
        status = "verified"
        decision = "incident_recovered"
        recovered = True
        blocking = False
        signals.append("fixture_recovery_path_verified")
    elif signal.status == "resolved" and plan is not None:
        status = "verified"
        decision = "incident_recovered"
        recovered = True
        blocking = False
        signals.append("incident_status_resolved")
    else:
        status = "unknown"
        decision = "incident_recovery_required"
        recovered = False
        blocking = False
        if not blocking_reasons:
            blocking_reasons.append("RECOVERY_EVIDENCE_INCOMPLETE")

    seed = (
        f"{signal.incident_id}:{status}:{decision}:"
        f"{','.join(sorted(signals))}:{','.join(sorted(blocking_reasons))}"
    )
    return IncidentRecoveryVerification(
        recovery_verification_id=f"ctrecver_{_hash_text(seed)[:16]}",
        incident_id=signal.incident_id,
        status=status,
        decision=decision,
        recovered=recovered,
        blocking=blocking,
        verification_signals=tuple(dict.fromkeys(signals)),
        blocking_reasons=tuple(dict.fromkeys(blocking_reasons)),
        evidence_hashes=_evidence_hashes(signal, plan, linkage, classification, impact),
        limitations=(
            "Recovery verification uses local fixture evidence and bucketed signals only.",
            "Production recovery must be confirmed by the owning team and trusted monitors.",
        ),
    )


def recovery_verification_to_json(verification: IncidentRecoveryVerification) -> str:
    return json.dumps(verification.to_dict(), indent=2, sort_keys=True) + "\n"


def load_recovery_verification_file(path: Path) -> IncidentRecoveryVerification:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentRecoveryVerificationError(
            f"recovery verification not found: {path}"
        ) from error
    if not isinstance(data, dict):
        raise IncidentRecoveryVerificationError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    hashes = payload.get("evidence_hashes", {})
    return IncidentRecoveryVerification(
        recovery_verification_id=str(payload.get("recovery_verification_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        status=str(payload.get("status", "unknown")),
        decision=str(payload.get("decision", "incident_recovery_required")),
        recovered=bool(payload.get("recovered", False)),
        blocking=bool(payload.get("blocking", False)),
        verification_signals=tuple(_strings(payload, "verification_signals")),
        blocking_reasons=tuple(_strings(payload, "blocking_reasons")),
        evidence_hashes={
            str(key): str(value)
            for key, value in cast(dict[object, object], hashes).items()
        }
        if isinstance(hashes, dict)
        else {},
        limitations=tuple(_strings(payload, "limitations")),
    )


def explain_recovery_verification(verification: IncidentRecoveryVerification) -> str:
    return (
        "# Incident recovery verification\n\n"
        f"Incident: {verification.incident_id}\n"
        f"Status: {verification.status}\n"
        f"Decision: {verification.decision}\n"
        f"Recovered: {verification.recovered}\n"
        f"Blocking: {verification.blocking}\n"
        f"Signals: {', '.join(verification.verification_signals) or 'none'}\n"
        f"Blocking reasons: {', '.join(verification.blocking_reasons) or 'none'}\n"
    )


def _fixture_verified(
    signal: IncidentSignal,
    plan: IncidentRecoveryPlan | None,
    linkage: IncidentReleaseLinkResult | None,
    classification: IncidentFailureClassification | None,
) -> bool:
    if signal.source != "fixture" or plan is None:
        return False
    if linkage is None or linkage.status != "linked":
        return False
    if classification is None or classification.primary_category == "unknown":
        return False
    return plan.recommended_option in {"rollback_release", "disable_feature_flag", "patch_forward"}


def _regression_still_failing(
    signal: IncidentSignal,
    classification: IncidentFailureClassification | None,
    plan: IncidentRecoveryPlan | None,
) -> bool:
    buckets = {bucket.lower().replace("_", "-") for bucket in signal.telemetry_buckets}
    if buckets.intersection({"regression-still-failing", "validation-rerun-failing"}):
        return True
    if classification is not None and "REGRESSION_STILL_FAILING" in classification.reason_codes:
        return True
    return plan is not None and "REGRESSION_STILL_FAILING" in plan.reason_codes


def _evidence_hashes(
    signal: IncidentSignal,
    plan: IncidentRecoveryPlan | None,
    linkage: IncidentReleaseLinkResult | None,
    classification: IncidentFailureClassification | None,
    impact: IncidentImpact | None,
) -> dict[str, str]:
    hashes = {"incident_signal": f"sha256:{_hash_json(signal.to_dict())}"}
    if plan is not None:
        hashes["recovery_plan"] = f"sha256:{_hash_json(plan.to_dict())}"
    if linkage is not None:
        hashes["release_linkage"] = f"sha256:{_hash_json(linkage.to_dict())}"
    if classification is not None:
        hashes["failure_classification"] = f"sha256:{_hash_json(classification.to_dict())}"
    if impact is not None:
        hashes["impact"] = f"sha256:{_hash_json(impact.to_dict())}"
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
