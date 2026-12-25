"""Agentic Change Evidence Bundle (Phase 8).

Binds the change record, scanner evidence, agentic context, conflict risk, and policy decision —
plus the linked Sensor/ADR/Trust/Gateway/Red Team proof hashes — into one source-free bundle with
the recommendation and honest limitations. Required artifacts (record, policy) missing -> fail;
optional
proof links missing -> warnings.
"""

from __future__ import annotations

from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

REQUIRED = ("change-record.json", "change-policy-decision.json")

_LIMITATIONS = (
    "Local demo / fixture data only; labeled local_demo. Not production or customer data.",
    "Source-free: no code, diffs, prompts, logs, paths, repo names, URLs, or secrets.",
    "Complements scanners — it records their status; it does not run or replace them.",
    "Buckets and hashes only; no confirmed vulnerabilities unless a fixture represents them.",
)


def _hash(value: object) -> str:
    return hash_obj(value) if value is not None else hash_obj(None)


def build_bundle(artifacts: dict[str, object]) -> dict[str, object]:
    """Build the change evidence bundle from stored artifacts."""
    record = artifacts.get("change-record.json")
    policy = artifacts.get("change-policy-decision.json")
    context = artifacts.get("agentic-context.json")

    recommendation = "insufficient_evidence"
    if isinstance(policy, dict):
        recommendation = str(
            cast("dict[str, object]", policy).get("recommendation", recommendation))

    linked_proof_hashes: list[str] = []
    if isinstance(context, dict):
        raw = cast("dict[str, object]", context).get("linked_artifact_hashes")
        if isinstance(raw, list):
            linked_proof_hashes = sorted(str(h) for h in cast("list[object]", raw))

    warnings: list[str] = []
    for name in ("scanner-evidence.json", "agentic-context.json", "coactive-change-risk.json"):
        if artifacts.get(name) is None:
            warnings.append(f"{name} missing")
    if not linked_proof_hashes:
        warnings.append("no linked area proofs")

    missing_required = [name for name in REQUIRED if artifacts.get(name) is None]

    bundle: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "change_record_hash": _hash(cast("object", record)),
        "scanner_evidence_hash": _hash(artifacts.get("scanner-evidence.json")),
        "agentic_context_hash": _hash(cast("object", context)),
        "conflict_risk_hash": _hash(artifacts.get("coactive-change-risk.json")),
        "policy_decision_hash": _hash(cast("object", policy)),
        "linked_proof_hashes": linked_proof_hashes,
        "recommendation": recommendation,
        "warnings": warnings,
        "limitations": list(_LIMITATIONS),
        "missing_required": missing_required,
        "state": "change_insufficient_evidence" if missing_required else "change_requires_review",
        "reason_code": (
            "CHANGE_POLICY_INSUFFICIENT_EVIDENCE" if missing_required
            else "CHANGE_EVIDENCE_BUNDLE_READY"),
    }
    bundle["artifact_hash"] = hash_obj(
        {k: v for k, v in bundle.items() if k not in ("warnings", "limitations")})
    if find_forbidden_keys(bundle):
        bundle["reason_code"] = "CHANGE_PRIVACY_VIOLATION"
    return bundle


def validate_bundle(bundle: object) -> dict[str, object]:
    if not isinstance(bundle, dict):
        return {"valid": False, "forbidden": [], "state": "change_evidence_invalid"}
    data = cast("dict[str, object]", bundle)
    required_hash_fields = (
        "change_record_hash", "policy_decision_hash", "recommendation", "artifact_hash")
    missing = [f for f in required_hash_fields if f not in data]
    forbidden = find_forbidden_keys(data)
    missing_required = data.get("missing_required")
    has_required = not (isinstance(missing_required, list) and missing_required)
    ok = not missing and not forbidden and has_required
    return {
        "valid": ok,
        "missing": missing,
        "forbidden": forbidden,
        "state": "change_requires_review" if ok else "change_evidence_invalid",
        "reason_code": (
            "CHANGE_EVIDENCE_BUNDLE_READY" if ok else (
                "CHANGE_PRIVACY_VIOLATION" if forbidden
                else "CHANGE_POLICY_INSUFFICIENT_EVIDENCE")),
    }


def explain_bundle(bundle: object) -> str:
    if not isinstance(bundle, dict):
        return "Evidence bundle: unknown."
    data = cast("dict[str, object]", bundle)
    return (
        f"Change evidence bundle: recommendation {data.get('recommendation', 'unknown')}; "
        f"{len(cast('list[object]', data.get('linked_proof_hashes', [])))} linked proof(s); "
        f"{len(cast('list[object]', data.get('warnings', [])))} warning(s). "
        "Binds change record, scanner evidence, context, conflict, and policy by hash."
    )
