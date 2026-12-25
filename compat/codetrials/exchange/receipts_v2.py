"""Public-key-signed Decision Receipt v2 (v4.3, Trial 018).

A Decision Receipt records *why* an action was admitted, refused, or sent for approval, signed by
the relying party so any party can verify it with only the enterprise's public key. It is wrapped in
Envelope v2 (payload type ``decision_receipt``), so it cannot be replayed as an Action Permit or a
passport. It carries hashes, buckets, and reason codes only — never a repository name, URL, tool
argument, or identity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange import envelope
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.signing import SigningProvider

RECEIPT_V2_VERSION = "2.0"


@dataclass(frozen=True, slots=True)
class ReceiptSpec:
    receipt_id: str
    admission_request_hash: str
    subject_agent_hash: str
    passport_hash: str
    evidence_manifest_hash: str
    policy_hash: str
    action_category: str
    resource_category_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    relying_party_issuer: str
    decided_at: str = "2026-08-01T12:05:00Z"
    permit_ref: str = ""
    approval_ref: str = ""
    revocation_status: str = "none"
    runtime_manifest_hash: str = ""
    attestation_result_hash: str = ""
    workload_identity_hash: str = ""
    attestation_expires_at: str = ""
    execution_receipt_required: bool = False
    operational_envelope_ref: str = ""
    context_pack_hash: str = ""
    memory_policy_hash: str = ""
    memory_influence_ref: str = ""


def receipt_payload(spec: ReceiptSpec) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": RECEIPT_V2_VERSION,
        "receipt_id": spec.receipt_id,
        "admission_request_hash": spec.admission_request_hash,
        "subject_agent_hash": spec.subject_agent_hash,
        "passport_hash": spec.passport_hash,
        "evidence_manifest_hash": spec.evidence_manifest_hash,
        "policy_hash": spec.policy_hash,
        "action_category": spec.action_category,
        "resource_category_hash": spec.resource_category_hash,
        "decision": spec.decision,
        "reason_codes": list(spec.reason_codes),
        "relying_party_issuer": spec.relying_party_issuer,
        "decided_at": spec.decided_at,
        "permit_ref": spec.permit_ref,
        "approval_ref": spec.approval_ref,
        "operational_envelope_ref": spec.operational_envelope_ref,
        "revocation_status": spec.revocation_status,
        "runtime_evidence": {
            "runtime_manifest_hash": spec.runtime_manifest_hash,
            "attestation_result_hash": spec.attestation_result_hash,
            "workload_identity_hash": spec.workload_identity_hash,
            "attestation_expires_at": spec.attestation_expires_at,
            "execution_receipt_required": spec.execution_receipt_required,
        },
        "limitations": [
            "records the admission decision, not downstream execution",
            "verifiable with the relying party's public key; not a certification",
        ],
        "label": "local_demo",
    }
    if spec.context_pack_hash or spec.memory_policy_hash or spec.memory_influence_ref:
        payload["memory_evidence"] = {
            "context_pack_hash": spec.context_pack_hash,
            "memory_policy_hash": spec.memory_policy_hash,
            "memory_influence_ref": spec.memory_influence_ref,
        }
    assert_exchange_public_artifact(payload, source="decision-receipt-v2.json")
    return payload


def build_receipt(spec: ReceiptSpec, provider: SigningProvider) -> dict[str, object]:
    """Build a public-key-signed Decision Receipt v2 wrapped in an Envelope v2."""
    return envelope.wrap("decision_receipt", receipt_payload(spec), provider)


@dataclass(frozen=True, slots=True)
class ReceiptVerification:
    ok: bool
    decision: str = ""
    reason_codes: tuple[str, ...] = ()
    payload: dict[str, object] = field(default_factory=dict[str, object])


def verify_receipt(envelope_obj: object, provider: SigningProvider) -> ReceiptVerification:
    """Verify a Decision Receipt v2's signature and type, returning the decoded decision."""
    payload = envelope.open_verified(envelope_obj, provider, expected_type="decision_receipt")
    if payload is None:
        return ReceiptVerification(False)
    codes = payload.get("reason_codes")
    reason_codes = tuple(str(c) for c in cast("list[object]", codes)) if isinstance(
        codes, list) else ()
    return ReceiptVerification(
        True, decision=str(payload.get("decision", "")), reason_codes=reason_codes,
        payload=payload)
