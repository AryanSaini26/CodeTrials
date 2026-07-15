"""Signed source-free continuous-monitoring proof (Phase 15).

An HMAC-signed attestation over the Control Tower evidence bundle hash and the posture snapshot.
Verified generically (pop the signature, recompute over the canonical payload) exactly like every
other CodeTrials area's proof. The proof signs source-free artifact hashes only — it attests the
recorded posture evidence over time, not global runtime safety, and it never exports or remediates.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

SCHEMA_VERSION = "1.0"

LIMITATIONS: tuple[str, ...] = (
    "proof_signs_source_free_control_tower_artifact_hashes_only",
    "proof_verifies_recorded_posture_evidence_over_time_not_global_runtime_safety",
    "proof_does_not_export_alerts_tickets_or_remediate_real_systems",
)


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def build_proof(
    bundle: dict[str, object] | None,
    snapshot: dict[str, object] | None,
    *,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a signed continuous-monitoring proof over the evidence bundle and snapshot."""
    b = bundle or {}
    s = snapshot or {}
    complete = b.get("evidence_status") == "complete"
    snapshot_hash = str(s.get("snapshot_hash", "unknown"))
    valid = complete and snapshot_hash != "unknown"

    reason_codes = ["CONTROL_TOWER_PROOF_VALID" if valid else "CONTROL_TOWER_PROOF_INVALID"]
    if not complete:
        reason_codes.append("CONTROL_TOWER_SNAPSHOT_INVALID")

    proof: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "proof_status": "control_tower_proof_valid" if valid else "control_tower_proof_invalid",
        "evidence_bundle_hash": str(b.get("artifact_hash", "unknown")),
        "snapshot_hash": snapshot_hash,
        "overall_risk_bucket": str(s.get("overall_risk_bucket", "unknown")),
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
        proof["reason_codes"] = ["CONTROL_TOWER_PRIVACY_VIOLATION"]
    return proof


def verify_proof(proof: object) -> bool:
    """Verify the continuous-monitoring proof signature and validity generically."""
    if not isinstance(proof, dict):
        return False
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    if not signature:
        return False
    if not verify_signature(_signed_payload(data), signature):
        return False
    if data.get("proof_status") != "control_tower_proof_valid":
        return False
    return not cast("list[object]", data.get("missing_required_artifacts", []))


def explain_proof(proof: object) -> dict[str, object]:
    if not isinstance(proof, dict):
        return {"proof_state": "invalid", "reason_codes": ["CONTROL_TOWER_PROOF_INVALID"]}
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "label": data.get("label", "local_demo"),
        "proof_status": data.get("proof_status", "control_tower_proof_invalid"),
        "signature_verified": bool(
            signature and verify_signature(_signed_payload(data), signature)),
        "snapshot_hash": data.get("snapshot_hash", "unknown"),
        "missing_required_artifacts": data.get("missing_required_artifacts", []),
        "reason_codes": data.get("reason_codes", []),
        "limitations": data.get("limitations", list(LIMITATIONS)),
    }
