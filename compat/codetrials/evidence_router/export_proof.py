"""Signed source-free export proof (Phase 15).

An HMAC-signed attestation over exactly what would be routed/exported: the finding hash, routing
evidence hash, destination profile hash, routing decision hash, normalized event hash, preview
payload hash, privacy validation hash, export mode bucket, and timestamp bucket. Verified
generically (pop the signature, recompute over the canonical payload) like every CodeTrials proof.

The proof signs source-free artifact hashes only — it attests *what would be routed*, not global
runtime safety, and it never exports or delivers anything.
"""

from __future__ import annotations

from typing import cast

from codetrials.evidence_router.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

SCHEMA_VERSION = "1.0"

LIMITATIONS: tuple[str, ...] = (
    "proof_signs_source_free_evidence_router_artifact_hashes_only",
    "proof_verifies_what_would_be_routed_not_global_runtime_safety",
    "proof_does_not_deliver_alerts_tickets_or_events",
)

_COVERED: tuple[tuple[str, str], ...] = (
    ("finding_hash", "finding_hash"),
    ("routing_evidence_hash", "routing_evidence_hash"),
    ("routing_decision_hash", "routing_decision_hash"),
    ("normalized_event_hash", "payload_hash"),
    ("preview_payload_hash", "payload_hash"),
)


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def _hash_of(artifact: object, key: str) -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value:
            return str(value)
    return "unknown"


def build_export_proof(
    *,
    finding: object = None,
    evidence: object = None,
    decision: object = None,
    normalized_event: object = None,
    preview: object = None,
    privacy_status: str = "passed",
    export_mode: str = "preview",
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a signed export proof over the source-free routing artifacts."""
    profile_name = _hash_of(decision, "destination_profile")
    covered: dict[str, str] = {
        "finding_hash": _hash_of(finding, "finding_hash"),
        "routing_evidence_hash": _hash_of(evidence, "routing_evidence_hash"),
        "destination_profile_hash": hash_obj({"destination_profile": profile_name}),
        "routing_decision_hash": _hash_of(decision, "routing_decision_hash"),
        "normalized_event_hash": _hash_of(normalized_event, "payload_hash"),
        "preview_payload_hash": _hash_of(preview, "payload_hash"),
    }
    privacy = privacy_status if privacy_status in ("passed", "failed", "unknown") else "unknown"
    covered["privacy_validation_hash"] = hash_obj({"privacy_status_bucket": privacy})

    missing = [name for name, value in covered.items() if value == "unknown"]
    required_missing = [
        name for name in ("finding_hash", "routing_decision_hash") if covered[name] == "unknown"]
    valid = privacy == "passed" and not required_missing

    reason_codes = ["ROUTER_EXPORT_PROOF_VALID" if valid else "ROUTER_EXPORT_PROOF_INVALID"]
    proof: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "proof_status": "route_proof_valid" if valid else "route_proof_invalid",
        "export_mode_bucket": export_mode if export_mode in (
            "preview", "dry_run", "confirm", "unknown") else "unknown",
        "timestamp_bucket": "bucketed",
        "privacy_status_bucket": privacy,
        "covered_artifact_hashes": covered,
        "missing_artifacts": missing,
        "missing_required_artifacts": required_missing,
        "limitations": list(LIMITATIONS),
        "reason_codes": reason_codes,
        "proof_signature": "",
    }
    proof["artifact_hash"] = hash_obj(_signed_payload(proof))
    proof["proof_signature"] = sign_canonical(_signed_payload(proof))
    if find_forbidden_keys(proof):
        proof["reason_codes"] = ["ROUTER_PRIVACY_VIOLATION"]
    return proof


def verify_export_proof(proof: object) -> bool:
    """Verify the export proof signature and validity generically."""
    if not isinstance(proof, dict):
        return False
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    if not signature:
        return False
    if not verify_signature(_signed_payload(data), signature):
        return False
    if data.get("proof_status") != "route_proof_valid":
        return False
    return not cast("list[object]", data.get("missing_required_artifacts", []))


def explain_export_proof(proof: object) -> dict[str, object]:
    if not isinstance(proof, dict):
        return {"proof_state": "invalid", "reason_codes": ["ROUTER_EXPORT_PROOF_INVALID"]}
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "label": data.get("label", "local_demo"),
        "proof_status": data.get("proof_status", "route_proof_invalid"),
        "signature_verified": bool(
            signature and verify_signature(_signed_payload(data), signature)),
        "export_mode_bucket": data.get("export_mode_bucket", "unknown"),
        "missing_required_artifacts": data.get("missing_required_artifacts", []),
        "reason_codes": data.get("reason_codes", []),
        "limitations": data.get("limitations", list(LIMITATIONS)),
    }
