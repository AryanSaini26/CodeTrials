"""Evidence manifest and signed assurance proof (Trials 037-040).

Builds a source-free evidence manifest over the contract version, compiled plan, result, the
per-objective results, source-artifact hashes, previous-run hash, exception state, and remediation
state; then signs an assurance proof over the manifest. Verified generically (pop the signature,
recompute) like every other CodeTrials proof, and independently by ``codetrials-verify``.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

SCHEMA_VERSION = "1.0"

LIMITATIONS: tuple[str, ...] = (
    "proof_signs_source_free_assurance_artifact_hashes_only",
    "proof_attests_recorded_assurance_evidence_not_global_runtime_safety",
    "proof_does_not_change_any_customer_system",
)


def build_manifest(
    *,
    run: object,
    exceptions_state: object = None,
    remediation_state: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free evidence manifest from the run and accountability state."""
    run_data = cast("dict[str, object]", run) if isinstance(run, dict) else {}
    results = [cast("dict[str, object]", r) for r in cast(
        "list[object]", run_data.get("objective_results", [])) if isinstance(r, dict)]
    objective_hashes = [hash_obj(result) for result in results]
    source_set: set[str] = set()
    for result in results:
        hashes = result.get("evidence_hashes", [])
        if isinstance(hashes, list):
            for h in cast("list[object]", hashes):
                text = str(h)
                if text and text != "unknown":
                    source_set.add(text)
    source_hashes = sorted(source_set)
    manifest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "contract_version_hash": str(run_data.get("contract_version_hash", "unknown")),
        "compiled_plan_hash": str(run_data.get("compiled_plan_hash", "unknown")),
        "result_hash": str(run_data.get("result_hash", "unknown")),
        "objective_result_hashes": objective_hashes,
        "source_artifact_hashes": source_hashes,
        "previous_run_hash": str(run_data.get("previous_run_hash", "none")),
        "exception_state_hash": _hash_of(exceptions_state, "exceptions_state_hash"),
        "remediation_state_hash": _hash_of(remediation_state, "remediation_state_hash"),
        "contract_status": str(run_data.get("contract_status", "insufficient_evidence")),
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": list(LIMITATIONS),
    }
    manifest["manifest_hash"] = hash_obj(
        {k: v for k, v in manifest.items() if k != "manifest_hash"})
    if find_forbidden_keys(manifest):
        manifest["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return manifest


def _hash_of(state: object, field: str) -> str:
    if isinstance(state, dict):
        value = cast("dict[str, object]", state).get(field)
        if value:
            return str(value)
    return "none"


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def build_proof(manifest: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a signed assurance proof over the evidence manifest."""
    data = cast("dict[str, object]", manifest) if isinstance(manifest, dict) else {}
    manifest_hash = str(data.get("manifest_hash", "unknown"))
    result_hash = str(data.get("result_hash", "unknown"))
    valid = manifest_hash != "unknown" and result_hash != "unknown"
    proof: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "codetrials-assurance-contract-proof",
        "label": label,
        "proof_status": "valid" if valid else "invalid",
        "manifest_hash": manifest_hash,
        "result_hash": result_hash,
        "contract_version_hash": str(data.get("contract_version_hash", "unknown")),
        "contract_status": str(data.get("contract_status", "insufficient_evidence")),
        "covered_hashes": {
            "manifest_hash": manifest_hash,
            "result_hash": result_hash,
            "compiled_plan_hash": str(data.get("compiled_plan_hash", "unknown")),
            "previous_run_hash": str(data.get("previous_run_hash", "none")),
            "exception_state_hash": str(data.get("exception_state_hash", "none")),
            "remediation_state_hash": str(data.get("remediation_state_hash", "none")),
        },
        "limitations": list(LIMITATIONS),
        "reason_codes": ["CONTRACT_PROOF_VALID" if valid else "CONTRACT_PROOF_INVALID"],
        "proof_signature": "",
    }
    proof["artifact_hash"] = hash_obj(_signed_payload(proof))
    proof["proof_signature"] = sign_canonical(_signed_payload(proof))
    if find_forbidden_keys(proof):
        proof["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return proof


def verify_proof(proof: object) -> bool:
    """Verify the assurance proof signature and validity generically."""
    if not isinstance(proof, dict):
        return False
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    if not signature:
        return False
    if not verify_signature(_signed_payload(data), signature):
        return False
    return data.get("proof_status") == "valid"


def explain_proof(proof: object) -> dict[str, object]:
    if not isinstance(proof, dict):
        return {"proof_state": "invalid", "reason_codes": ["CONTRACT_PROOF_INVALID"]}
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "label": data.get("label", "local_demo"),
        "proof_status": data.get("proof_status", "invalid"),
        "signature_verified": bool(
            signature and verify_signature(_signed_payload(data), signature)),
        "contract_status": data.get("contract_status", "insufficient_evidence"),
        "manifest_hash": data.get("manifest_hash", "unknown"),
        "reason_codes": data.get("reason_codes", []),
        "limitations": data.get("limitations", list(LIMITATIONS)),
    }


def is_contract_proof(payload: object) -> bool:
    return (isinstance(payload, dict)
            and cast("dict[str, object]", payload).get("artifact_type")
            == "codetrials-assurance-contract-proof")
