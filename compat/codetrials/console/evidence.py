"""Evidence and proof summary model (Phase 10).

Summarizes evidence and proof status across areas, and verifies each area's stored proof
**generically** — every CodeTrials proof signs its ``to_dict(with_signature=False)`` with the same
HMAC helper, so verification recomputes the signature over the stored proof minus its signature. No
per-area coupling. Public-safe: statuses, hashes, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.console.common import verify_signature

EVIDENCE_FIELDS: tuple[str, ...] = (
    "sensor_proof_status",
    "pilot_proof_status",
    "adr_proof_status",
    "trust_proof_status",
    "gateway_proof_status",
    "redteam_proof_status",
    "event_store_status",
    "replay_status",
    "export_status",
    "audit_package_status",
    "linked_artifact_hashes",
)

Artifacts = dict[str, dict[str, object]]

# area -> (filename, proof label).
_PROOF_FILES: tuple[tuple[str, str, str], ...] = (
    ("sensor", "sensor-proof.json", "sensor_proof_status"),
    ("pilot", "pilot-proof.json", "pilot_proof_status"),
    ("adr", "adr-proof.json", "adr_proof_status"),
    ("trust", "trust-proof.json", "trust_proof_status"),
    ("gateway", "gateway-proof.json", "gateway_proof_status"),
    ("redteam", "redteam-proof.json", "redteam_proof_status"),
)


def _verify_proof(proof: object) -> str:
    """Generic proof verification: recompute the HMAC over the proof minus its signature."""
    if not isinstance(proof, dict):
        return "missing"
    data = dict(cast("dict[str, object]", proof))
    signature = data.pop("signature", None)
    if not isinstance(signature, str) or not signature:
        return "unknown"
    return "valid" if verify_signature(data, signature) else "invalid"


def verify_linked_proofs(area_files: Artifacts) -> dict[str, object]:
    """Verify every area's stored proof generically and report per-area status."""
    results: dict[str, str] = {}
    hashes: list[str] = []
    for area, filename, _label in _PROOF_FILES:
        proof = area_files.get(area, {}).get(filename)
        status = _verify_proof(proof)
        results[area] = status
        if isinstance(proof, dict):
            proof_id = cast("dict[str, object]", proof).get("proof_id")
            if proof_id:
                hashes.append(str(proof_id))
    invalid = [area for area, status in results.items() if status == "invalid"]
    valid = [area for area, status in results.items() if status == "valid"]
    overall = "console_proofs_invalid" if invalid else (
        "console_proofs_valid" if valid else "console_evidence_incomplete")
    return {
        "results": dict(sorted(results.items())),
        "valid_count": len(valid),
        "invalid_count": len(invalid),
        "linked_artifact_hashes": sorted(set(hashes)),
        "state": overall,
        "reason_code": (
            "CONSOLE_PROOFS_INVALID" if invalid else
            "CONSOLE_PROOFS_VALID" if valid else "CONSOLE_EVIDENCE_READY"),
    }


def explain_linked_proofs(verification: object) -> str:
    if not isinstance(verification, dict):
        return "Linked proof verification: unknown."
    data = cast("dict[str, object]", verification)
    return (
        f"Linked proofs: {data.get('valid_count', 0)} valid, "
        f"{data.get('invalid_count', 0)} invalid; state {data.get('state', 'unknown')}. "
        "Each proof is verified generically by recomputing its HMAC signature."
    )


def build_evidence(area_files: Artifacts) -> dict[str, object]:
    """Build the evidence summary from proofs, event store, replay, and exports."""
    verification = verify_linked_proofs(area_files)
    results = cast("dict[str, str]", verification["results"])
    sensor = area_files.get("sensor", {})

    store = sensor.get("sensor-event-store.jsonl")
    store_status = "valid" if isinstance(store, str) and store.strip() else "missing"
    replay = sensor.get("replay-result.json")
    replay_status = "missing"
    if isinstance(replay, dict):
        replay_status = str(cast("dict[str, object]", replay).get("replay_status", "unknown"))
    export_status = "ready" if sensor.get("otel-export.json") is not None else "missing"
    audit_status = "ready" if area_files.get("trust", {}).get(
        "trust-oscal.json") is not None else "missing"

    evidence: dict[str, object] = {
        "sensor_proof_status": results.get("sensor", "missing"),
        "pilot_proof_status": results.get("pilot", "missing"),
        "adr_proof_status": results.get("adr", "missing"),
        "trust_proof_status": results.get("trust", "missing"),
        "gateway_proof_status": results.get("gateway", "missing"),
        "redteam_proof_status": results.get("redteam", "missing"),
        "event_store_status": store_status,
        "replay_status": replay_status,
        "export_status": export_status,
        "audit_package_status": audit_status,
        "linked_artifact_hashes": verification["linked_artifact_hashes"],
        "overall_status": verification["state"],
    }
    return evidence
