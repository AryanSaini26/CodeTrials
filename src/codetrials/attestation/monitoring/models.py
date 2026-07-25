"""Scheduled re-attestation, source-free drift, Signals, and recovery."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.identity import AttestedWorkloadIdentity, IdentityRegistry
from codetrials.attestation.manifests import RuntimeReferenceManifest
from codetrials.attestation.providers import (
    AttestationEvidence,
    AttestationEvidenceProvider,
    EvidenceRequest,
)
from codetrials.attestation.secrets import SecretReleaseBroker
from codetrials.exchange.common import hash_obj, make_id
from codetrials.signals.events.model import AssuranceEvent
from codetrials.signals.generator import generate_event
from codetrials.signals.subjects import SignalSubject

DriftStatus = Literal[
    "expected_rotation",
    "approved_update",
    "review_required",
    "blocking_change",
    "compromise_suspected",
    "evidence_unavailable",
]


class RuntimeSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    snapshot_id: str
    captured_at: str
    available: bool = True
    evidence: AttestationEvidence | None = None
    manifest: RuntimeReferenceManifest
    workload_identity_hash: str
    workload_key_hash: str
    reference_value_revoked: bool = False
    endorsement_revoked: bool = False
    limitations: list[str] = Field(default_factory=lambda: [])


class ReattestationSchedule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schedule_id: str
    interval_seconds: int = Field(ge=1)
    last_attested_at: str
    next_attestation_at: str
    enabled: bool = True


class DriftReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_id: str
    previous_snapshot_hash: str
    current_snapshot_hash: str
    status: DriftStatus
    changes: list[str]
    reasons: list[str]
    required_actions: list[str]
    approved_change_hash: str | None = None
    privacy: str = "source-free drift categories and snapshot hashes only"


class DriftEnforcement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passport_action: Literal["none", "re_evaluate", "suspend"]
    permit_action: Literal["none", "re_evaluate", "revoke"]
    secret_action: Literal["none", "re_evaluate", "revoke_future_release"]
    identity_action: Literal["none", "rotate", "suspend"]
    reasons: list[str]


class RecoveryPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_id: str
    status: Literal["approved_update", "recovery_required"]
    approval_hash: str | None = None
    steps: list[str]
    new_baseline_allowed: bool


def run_scheduled_reattest(
    schedule: ReattestationSchedule,
    provider: AttestationEvidenceProvider,
    request: EvidenceRequest,
    manifest: RuntimeReferenceManifest,
    identity: AttestedWorkloadIdentity,
    *,
    captured_at: str,
) -> RuntimeSnapshot:
    if not schedule.enabled or captured_at < schedule.next_attestation_at:
        raise ValueError("re-attestation is not due")
    if not provider.detect_availability():
        return _snapshot(
            captured_at,
            manifest,
            identity,
            evidence=None,
            available=False,
            limitations=["evidence_provider_unavailable"],
        )
    raw = provider.request_evidence(request)
    evidence = provider.normalize_claims(raw, request)
    return _snapshot(captured_at, manifest, identity, evidence=evidence)


def compare_runtime_state(
    previous: RuntimeSnapshot,
    current: RuntimeSnapshot,
    *,
    approved_changes: list[str] | None = None,
    expected_key_rotation: bool = False,
) -> DriftReport:
    approved = set(approved_changes or [])
    changes = _changes(previous, current)
    status, reasons = _classify(
        previous,
        current,
        changes,
        approved,
        expected_key_rotation,
    )
    actions = {
        "expected_rotation": ["rotate_identity", "re_evaluate_permits"],
        "approved_update": ["issue_fresh_identity", "record_approved_baseline"],
        "review_required": ["hold_new_permits", "request_security_review"],
        "blocking_change": ["suspend_identity", "revoke_permits", "revoke_secret_release"],
        "compromise_suspected": [
            "suspend_identity",
            "revoke_permits",
            "revoke_secret_release",
            "open_incident",
        ],
        "evidence_unavailable": ["deny_new_access", "restore_attestation_provider"],
    }[status]
    return DriftReport(
        report_id=make_id(
            "runtime-drift",
            [previous.snapshot_id, current.snapshot_id, changes, status],
        ),
        previous_snapshot_hash=hash_obj(previous.model_dump(mode="json")),
        current_snapshot_hash=hash_obj(current.model_dump(mode="json")),
        status=status,
        changes=changes,
        reasons=reasons,
        required_actions=actions,
        approved_change_hash=(
            hash_obj(sorted(approved)) if approved and set(changes).issubset(approved) else None
        ),
    )


def apply_drift_enforcement(
    report: DriftReport,
    identity: AttestedWorkloadIdentity,
    identity_registry: IdentityRegistry,
    secret_broker: SecretReleaseBroker,
    *,
    attestation_result_hash: str,
) -> DriftEnforcement:
    if report.status in {"blocking_change", "compromise_suspected", "evidence_unavailable"}:
        identity_registry.suspend(identity.identity_id)
        secret_broker.revoke_after_drift(
            identity_id=identity.identity_id,
            attestation_result_hash=attestation_result_hash,
        )
        return DriftEnforcement(
            passport_action="suspend",
            permit_action="revoke",
            secret_action="revoke_future_release",
            identity_action="suspend",
            reasons=report.reasons,
        )
    if report.status == "expected_rotation":
        return DriftEnforcement(
            passport_action="re_evaluate",
            permit_action="re_evaluate",
            secret_action="re_evaluate",
            identity_action="rotate",
            reasons=report.reasons,
        )
    return DriftEnforcement(
        passport_action="re_evaluate",
        permit_action="re_evaluate",
        secret_action="re_evaluate",
        identity_action="none",
        reasons=report.reasons,
    )


def drift_signals(
    report: DriftReport,
    current: RuntimeSnapshot,
    *,
    issuer: str = "codetrials-attestation-verifier",
) -> list[AssuranceEvent]:
    subject = SignalSubject(
        subject_agent_hash=current.manifest.agent_identity_hash,
        issuer_reference=issuer,
        passport_id_hash=current.manifest.passport_hash,
        agent_card_hash=current.manifest.agent_card_hash,
    )
    event_types = _event_types(report.changes, report.status)
    return [
        generate_event(
            event_type_name=event_type,
            subject=subject,
            issuer=issuer,
            previous_status="healthy",
            current_status=(
                "compromised"
                if report.status == "compromise_suspected"
                else ("stale" if report.status == "evidence_unavailable" else "changed")
            ),
            issued_at=current.captured_at,
            effective_at=current.captured_at,
            passport_hash=current.manifest.passport_hash,
            evidence_manifest_hash=report.current_snapshot_hash,
            authority_hash=current.manifest.authority_hash,
            agent_card_hash=current.manifest.agent_card_hash,
        )
        for event_type in event_types
    ]


def approve_drift(report: DriftReport, *, approval_hash: str | None) -> RecoveryPlan:
    if approval_hash and report.status in {"review_required", "blocking_change"}:
        return RecoveryPlan(
            report_id=report.report_id,
            status="approved_update",
            approval_hash=approval_hash,
            steps=[
                "capture_fresh_reference_values",
                "issue_fresh_attestation_result",
                "rotate_workload_identity",
                "re_evaluate_secret_and_permit_policy",
            ],
            new_baseline_allowed=True,
        )
    return RecoveryPlan(
        report_id=report.report_id,
        status="recovery_required",
        steps=[
            "restore_known_good_runtime",
            "collect_fresh_attestation",
            "complete_security_review",
        ],
        new_baseline_allowed=False,
    )


def _snapshot(
    captured_at: str,
    manifest: RuntimeReferenceManifest,
    identity: AttestedWorkloadIdentity,
    *,
    evidence: AttestationEvidence | None,
    available: bool = True,
    limitations: list[str] | None = None,
) -> RuntimeSnapshot:
    projection = {
        "captured_at": captured_at,
        "manifest": manifest.runtime_id,
        "identity": identity.identity_id,
        "evidence": evidence.raw_evidence_hash if evidence else "unavailable",
    }
    return RuntimeSnapshot(
        snapshot_id=make_id("runtime-snapshot", [projection]),
        captured_at=captured_at,
        available=available,
        evidence=evidence,
        manifest=manifest,
        workload_identity_hash=hash_obj(identity.model_dump(mode="json")),
        workload_key_hash=identity.workload_public_key_hash,
        limitations=limitations or [],
    )


def _changes(previous: RuntimeSnapshot, current: RuntimeSnapshot) -> list[str]:
    changes: list[str] = []
    before = previous.evidence
    after = current.evidence
    if not current.available or after is None:
        changes.append("evidence_unavailable")
        return changes
    if before is None:
        changes.append("measurement_change")
    else:
        if before.measurements != after.measurements:
            changes.append("measurement_change")
        if before.tcb_status != after.tcb_status:
            changes.append("tcb_change")
        if before.debug != after.debug:
            changes.append("debug_state_change")
        if before.platform_identity_category != after.platform_identity_category:
            changes.append("platform_change")
    manifest_fields = {
        "image_change": "artifact_digest",
        "model_change": "model_digest",
        "tool_change": "tool_bundle_digest",
        "configuration_change": "configuration_digest",
        "policy_change": "policy_digest",
    }
    for name, field in manifest_fields.items():
        if getattr(previous.manifest, field) != getattr(current.manifest, field):
            changes.append(name)
    if previous.workload_key_hash != current.workload_key_hash:
        changes.append("workload_key_change")
    if current.reference_value_revoked:
        changes.append("reference_value_revoked")
    if current.endorsement_revoked:
        changes.append("endorsement_revoked")
    return sorted(changes)


def _classify(
    previous: RuntimeSnapshot,
    current: RuntimeSnapshot,
    changes: list[str],
    approved: set[str],
    expected_key_rotation: bool,
) -> tuple[DriftStatus, list[str]]:
    del previous
    if "evidence_unavailable" in changes:
        return "evidence_unavailable", ["attestation_evidence_unavailable"]
    evidence = current.evidence
    if evidence is not None and (
        evidence.debug
        or evidence.tcb_status == "revoked"
        or current.reference_value_revoked
        or current.endorsement_revoked
    ):
        return "compromise_suspected", ["runtime_compromise_indicator"]
    if changes == ["workload_key_change"] and expected_key_rotation:
        return "expected_rotation", ["approved_workload_key_rotation"]
    if changes and set(changes).issubset(approved):
        return "approved_update", ["change_matches_explicit_approval"]
    blocking = {
        "measurement_change",
        "image_change",
        "model_change",
        "tool_change",
        "configuration_change",
        "policy_change",
        "workload_key_change",
        "platform_change",
    }
    if set(changes).intersection(blocking):
        return "blocking_change", ["unapproved_runtime_binding_changed"]
    return "review_required", ["runtime_change_requires_review"]


def _event_types(changes: list[str], status: DriftStatus) -> list[str]:
    mapping = {
        "measurement_change": "measurement-changed",
        "tcb_change": "tcb-status-changed",
        "debug_state_change": "debug-mode-detected",
        "workload_key_change": "workload-key-changed",
        "reference_value_revoked": "reference-value-revoked",
        "endorsement_revoked": "endorsement-revoked",
        "evidence_unavailable": "runtime-attestation-expired",
    }
    values = [mapping[item] for item in changes if item in mapping]
    if status == "compromise_suspected":
        values.append("platform-compromise-suspected")
    if not values:
        values.append("runtime-attested")
    return sorted(set(values))
