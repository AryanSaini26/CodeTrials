"""SLSA-inspired agentic change provenance export (Phase 9).

Produces a provenance document *inspired by* the SLSA provenance shape for agentic changes. It is
explicitly **not** SLSA-certified and makes no official-compliance claim — it is a local_demo export
describing how CodeTrials evaluated the change. Source-free: hashes, categories, and buckets only.
"""

from __future__ import annotations

from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj

PREDICATE_TYPE = "codetrials.dev/agentic-change-provenance/v1"
SLSA_NOTE = (
    "SLSA-inspired local_demo provenance export — not SLSA-certified, not a compliance claim.")


def export_provenance(artifacts: dict[str, object]) -> dict[str, object]:
    """Export an SLSA-inspired provenance document from the change artifacts."""
    record = cast("dict[str, object]", artifacts.get("change-record.json") or {})
    policy = cast("dict[str, object]", artifacts.get("change-policy-decision.json") or {})
    bundle = cast("dict[str, object]", artifacts.get("change-evidence-bundle.json") or {})
    scanner = cast("dict[str, object]", artifacts.get("scanner-evidence.json") or {})

    change_hash = str(record.get("change_hash", "unknown"))
    recommendation = str(policy.get("recommendation", "insufficient_evidence"))

    provenance: dict[str, object] = {
        "schema": "codetrials-agentic-change-provenance",
        "slsa_inspired": True,
        "slsa_certified": False,
        "note": SLSA_NOTE,
        "label": "local_demo",
        "predicateType": PREDICATE_TYPE,
        "subject": [{"name": "agentic_change", "digest": {"changehash": change_hash}}],
        "buildDefinition": {
            "buildType": "codetrials.dev/agentic-change/v1",
            "externalParameters": {
                "change_type_category": str(record.get("change_type_category", "unknown")),
                "agent_category": str(record.get("agent_category", "unknown")),
                "source_system_category": str(record.get("source_system_category", "unknown")),
                "change_size_bucket": str(record.get("change_size_bucket", "unknown")),
            },
            "resolvedDependencies": [
                {"name": "scanner_evidence", "digest": {"sha256": str(
                    bundle.get("scanner_evidence_hash", hash_obj(None)))},
                 "annotations": {"overall_status_bucket": str(
                     scanner.get("overall_status_bucket", "missing"))}},
                {"name": "agentic_context", "digest": {"sha256": str(
                    bundle.get("agentic_context_hash", hash_obj(None)))}},
                {"name": "conflict_risk", "digest": {"sha256": str(
                    bundle.get("conflict_risk_hash", hash_obj(None)))}},
            ],
        },
        "runDetails": {
            "builder": {"id": "codetrials.dev/change-assurance"},
            "metadata": {
                "invocationId": str(record.get("change_id", "unknown")),
                "policy_decision": recommendation,
                "decision_state": str(policy.get("decision_state", "change_insufficient_evidence")),
                "confidence_bucket": str(policy.get("confidence_bucket", "low")),
            },
            "resolvedEvidenceHashes": {
                "change_record": str(bundle.get("change_record_hash", hash_obj(record))),
                "policy_decision": str(bundle.get("policy_decision_hash", hash_obj(policy))),
                "linked_proofs": bundle.get("linked_proof_hashes", []),
            },
        },
        "policy_decision": recommendation,
        "proof_status": "pending",
        "state": "change_requires_review",
    }
    provenance["artifact_hash"] = hash_obj(provenance)
    provenance["reason_code"] = (
        "CHANGE_PRIVACY_VIOLATION" if find_forbidden_keys(provenance)
        else "CHANGE_PUBLIC_ARTIFACT_READY")
    return provenance


def validate_provenance(provenance: object) -> dict[str, object]:
    if not isinstance(provenance, dict):
        return {"valid": False, "forbidden": [], "state": "change_evidence_invalid"}
    data = cast("dict[str, object]", provenance)
    errors: list[str] = []
    if data.get("predicateType") != PREDICATE_TYPE:
        errors.append("wrong predicateType")
    if data.get("slsa_certified") is not False:
        errors.append("must declare slsa_certified: false")
    for field in ("subject", "buildDefinition", "runDetails"):
        if field not in data:
            errors.append(f"missing {field}")
    forbidden = find_forbidden_keys(data)
    ok = not errors and not forbidden
    return {
        "valid": ok,
        "errors": errors,
        "forbidden": forbidden,
        "state": "change_requires_review" if ok else "change_evidence_invalid",
        "reason_code": (
            "CHANGE_PUBLIC_ARTIFACT_READY" if ok else (
                "CHANGE_PRIVACY_VIOLATION" if forbidden else "CHANGE_RECORD_INVALID")),
    }


def explain_provenance(provenance: object) -> str:
    if not isinstance(provenance, dict):
        return "Provenance: unknown."
    data = cast("dict[str, object]", provenance)
    return (
        f"Agentic change provenance ({data.get('predicateType', 'unknown')}): "
        f"decision {data.get('policy_decision', 'unknown')}. "
        "SLSA-inspired local_demo export — not SLSA-certified and not a compliance claim. "
        "Source-free: hashes, categories, and buckets only."
    )
