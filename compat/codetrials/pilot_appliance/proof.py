"""Assessment evidence bundle and signed proof (Phase 15).

Builds a source-free assessment evidence bundle over every assessment artifact hash, and an
HMAC-signed proof over the bundle. Verified generically (pop the signature, recompute over the
canonical payload) like every other CodeTrials proof. The proof attests the recorded source-free
assessment evidence — not global runtime safety — and never exports or remediates.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    contained_output_path,
)

SCHEMA_VERSION = "1.0"

LIMITATIONS: tuple[str, ...] = (
    "proof_signs_source_free_assessment_artifact_hashes_only",
    "proof_attests_recorded_assessment_evidence_not_global_runtime_safety",
    "proof_does_not_export_or_remediate_real_systems",
)

# Covered artifact -> (store name, hash field). Required artifacts must be present to be valid.
_COVERED: tuple[tuple[str, str, str, bool], ...] = (
    ("scope", "assessment-scope.yaml", "assessment_hash", False),
    ("connection_plan", "connection-plan.json", "connection_plan_hash", False),
    ("run", "assessment-run.json", "assessment_run_hash", True),
    ("findings", "assessment-findings.json", "findings_hash", True),
    ("review_state", "finding-review-state.json", "review_state_hash", False),
    ("remediation_roadmap", "remediation-roadmap.md", "", False),
    ("evidence_bundle", "assessment-evidence-bundle.json", "artifact_hash", False),
)


def _text_hash(payload: object, field: str) -> str:
    if isinstance(payload, dict) and field:
        value = cast("dict[str, object]", payload).get(field)
        if value:
            return str(value)
    if isinstance(payload, (str, dict)):
        return hash_obj(cast("object", payload))
    return "unknown"


def build_bundle(artifacts: dict[str, object], *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free assessment evidence bundle from the available artifacts."""
    covered: dict[str, str] = {}
    missing_required: list[str] = []
    for name, store_name, field, required in _COVERED:
        payload = artifacts.get(name if name in artifacts else store_name)
        if payload is None:
            covered[name] = "unknown"
            if required:
                missing_required.append(name)
            continue
        covered[name] = _text_hash(payload, field)
        if required and covered[name] == "unknown":
            missing_required.append(name)
    # Downstream artifact hashes provided as plain strings.
    for extra in ("report_hash", "executive_summary_hash", "security_review_package_hash",
                  "success_summary_hash", "renewal_proposal_hash"):
        if extra in artifacts and artifacts[extra] is not None:
            covered[extra] = str(artifacts[extra])
    status = "complete" if not missing_required else "incomplete"
    bundle: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "evidence_status": status,
        "covered_artifact_hashes": covered,
        "missing_required_artifacts": missing_required,
        "reason_codes": (
            ["ASSESSMENT_EVIDENCE_PACKAGE_READY"] if status == "complete"
            else ["ASSESSMENT_FINDINGS_EMPTY"]),
        "limitations": ["bundle_is_source_free_artifact_hashes_only"],
    }
    bundle["artifact_hash"] = hash_obj({k: v for k, v in bundle.items() if k != "artifact_hash"})
    if find_forbidden_keys(bundle):
        bundle["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return bundle


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["proof_signature"] = ""
    return data


def build_proof(bundle: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a signed assessment proof over the evidence bundle."""
    b = cast("dict[str, object]", bundle) if isinstance(bundle, dict) else {}
    complete = b.get("evidence_status") == "complete"
    bundle_hash = str(b.get("artifact_hash", "unknown"))
    valid = complete and bundle_hash != "unknown"
    proof: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "proof_status": "assessment_proof_valid" if valid else "assessment_proof_invalid",
        "evidence_bundle_hash": bundle_hash,
        "covered_artifact_hashes": dict(
            cast("dict[str, str]", b.get("covered_artifact_hashes", {}))),
        "missing_required_artifacts": list(
            cast("list[str]", b.get("missing_required_artifacts", []))),
        "limitations": list(LIMITATIONS),
        "reason_codes": ["ASSESSMENT_PROOF_VALID" if valid else "ASSESSMENT_PROOF_INVALID"],
        "proof_signature": "",
    }
    proof["artifact_hash"] = hash_obj(_signed_payload(proof))
    proof["proof_signature"] = sign_canonical(_signed_payload(proof))
    if find_forbidden_keys(proof):
        proof["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return proof


def verify_proof(proof: object) -> bool:
    """Verify the assessment proof signature and validity generically."""
    if not isinstance(proof, dict):
        return False
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    if not signature:
        return False
    if not verify_signature(_signed_payload(data), signature):
        return False
    if data.get("proof_status") != "assessment_proof_valid":
        return False
    return not cast("list[object]", data.get("missing_required_artifacts", []))


def explain_proof(proof: object) -> dict[str, object]:
    if not isinstance(proof, dict):
        return {"proof_state": "invalid", "reason_codes": ["ASSESSMENT_PROOF_INVALID"]}
    data = cast("dict[str, object]", proof)
    signature = str(data.get("proof_signature", ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "label": data.get("label", "local_demo"),
        "proof_status": data.get("proof_status", "assessment_proof_invalid"),
        "signature_verified": bool(
            signature and verify_signature(_signed_payload(data), signature)),
        "evidence_bundle_hash": data.get("evidence_bundle_hash", "unknown"),
        "missing_required_artifacts": data.get("missing_required_artifacts", []),
        "reason_codes": data.get("reason_codes", []),
        "limitations": data.get("limitations", list(LIMITATIONS)),
    }


def build_evidence_package(
    bundle: dict[str, object], proof: dict[str, object], out: Path,
) -> Path:
    """Write a source-free assessment evidence package directory (or .zip)."""
    for payload, name in ((bundle, "assessment-evidence-bundle.json"),
                          (proof, "assessment-proof.json")):
        assert_pilot_public_artifact(payload, source=name)
    if out.suffix == ".zip":
        with tempfile.TemporaryDirectory(prefix="codetrials-assessment-pkg-") as tmp:
            staging = Path(tmp) / "package"
            staging.mkdir(parents=True, exist_ok=True)
            _write_package(staging, bundle, proof)
            archive = shutil.make_archive(str(out.with_suffix("")), "zip", staging)
        return Path(archive)
    out.mkdir(parents=True, exist_ok=True)
    _write_package(out, bundle, proof)
    return out


def _write_package(
    directory: Path, bundle: dict[str, object], proof: dict[str, object],
) -> None:
    readme = (
        "# CodeTrials AI Coding Agent Security Assessment — evidence package (local_demo)\n\n"
        "Source-free: artifact hashes, buckets, and a signed proof only. No source, names, URLs, "
        "or identities. Verify with `codetrials assessment proof verify assessment-proof.json`.\n")
    for name, payload in (("assessment-evidence-bundle.json", bundle),
                          ("assessment-proof.json", proof)):
        path = contained_output_path(directory, directory / name)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (contained_output_path(directory, directory / "README.md")).write_text(readme, encoding="utf-8")
