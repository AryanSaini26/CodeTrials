"""Signed source-free identity authorization proof (Phase 14).

An HMAC-signed attestation over the identity evidence bundle hash and the policy decision. Verified
generically (pop the signature, recompute over the canonical payload) exactly like every other
CodeTrials area's proof. The proof signs source-free artifact hashes only — it attests to the
recorded evidence and decision, not to global runtime safety.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

SCHEMA_VERSION = "1.0"

LIMITATIONS: tuple[str, ...] = (
    "proof_signs_source_free_identity_artifact_hashes_only",
    "proof_verifies_recorded_evidence_and_decision_not_global_runtime_safety",
    "proof_does_not_grant_or_revoke_real_access",
)


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def build_proof(
    bundle: dict[str, object] | None,
    decision: dict[str, object] | None,
    *,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a signed identity authorization proof over the evidence bundle and decision."""
    b = bundle or {}
    d = decision or {}
    complete = b.get("evidence_status") == "complete"
    recommendation = str(d.get("recommendation", "insufficient_evidence"))
    valid = complete and recommendation in (
        "allow_with_evidence", "require_human_approval", "deny_until_fixed", "revoke_or_rotate")

    reason_codes = ["IDENTITY_PROOF_VALID" if valid else "IDENTITY_PROOF_INVALID"]
    if not complete:
        reason_codes.append("IDENTITY_POLICY_INSUFFICIENT_EVIDENCE")

    proof: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "proof_status": "identity_proof_valid" if valid else "identity_proof_invalid",
        "evidence_bundle_hash": str(b.get("artifact_hash", "unknown")),
        "policy_decision_hash": str(d.get("artifact_hash", "unknown")),
        "recommendation": recommendation,
        "decision_state": str(d.get("decision_state", "unknown")),
        "covered_artifact_hashes": dict(
            cast("dict[str, str]", b.get("required_artifact_hashes", {}))),
        "missing_required_artifacts": list(
            cast("list[str]", b.get("missing_required_artifacts", []))),
        "limitations": list(LIMITATIONS),
        "reason_codes": reason_codes,
        "proof_signature": "",
    }
    proof["artifact_hash"] = hash_obj(_signed_payload(proof))
    proof["proof_signature"] = sign_canonical(_signed_payload(proof))
    if find_forbidden_keys(proof):
        proof["reason_codes"] = ["IDENTITY_PRIVACY_VIOLATION"]
    return proof


def verify_proof(proof: object) -> bool:
    """Verify the identity proof signature and validity generically."""
    if not isinstance(proof, dict):
        return False
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    if not signature:
        return False
    if not verify_signature(_signed_payload(data), signature):
        return False
    if data.get("proof_status") != "identity_proof_valid":
        return False
    return not cast("list[object]", data.get("missing_required_artifacts", []))


def explain_proof(proof: object) -> dict[str, object]:
    if not isinstance(proof, dict):
        return {"proof_state": "invalid", "reason_codes": ["IDENTITY_PROOF_INVALID"]}
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "label": data.get("label", "local_demo"),
        "proof_status": data.get("proof_status", "identity_proof_invalid"),
        "signature_verified": bool(
            signature and verify_signature(_signed_payload(data), signature)),
        "recommendation": data.get("recommendation", "insufficient_evidence"),
        "missing_required_artifacts": data.get("missing_required_artifacts", []),
        "reason_codes": data.get("reason_codes", []),
        "limitations": data.get("limitations", list(LIMITATIONS)),
    }
