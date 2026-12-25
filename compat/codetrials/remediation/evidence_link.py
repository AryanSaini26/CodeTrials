"""Fold remediation evidence into bundles, ACV packages, and AI-SBOMs.

Builds a tamper-evident remediation evidence bundle (finding, exploitability proof, plan,
verification report, risk delta, and the signed remediation proof, plus a hash index) and
produces the references that the ACV package and AI-SBOM embed. All bundle contents are
public-safe.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.remediation.proof import build_remediation_proof, verify_remediation_proof
from codetrials.remediation.store import load_record


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def collect_remediation_artifacts(repo_root: Path, finding_id: str) -> dict[str, str]:
    proof = build_remediation_proof(repo_root, finding_id)
    return {
        "remediation-proof.json": json.dumps(proof.to_dict(), indent=2),
        "finding.json": json.dumps(load_record(repo_root, "findings", finding_id), indent=2),
        "exploitability-proof.json": json.dumps(
            load_record(repo_root, "exploitability", finding_id), indent=2),
        "remediation-plan.json": json.dumps(
            load_record(repo_root, "plans", finding_id), indent=2),
        "verification-report.json": json.dumps(
            load_record(repo_root, "verification", finding_id), indent=2),
        "risk-delta.json": json.dumps(
            load_record(repo_root, "verification", f"{finding_id}-risk-delta"), indent=2),
    }


def build_remediation_evidence_bundle(repo_root: Path, finding_id: str, out_zip: Path) -> Path:
    artifacts = collect_remediation_artifacts(repo_root, finding_id)
    index = {name: _sha(text) for name, text in artifacts.items()}
    manifest = {"bundle_version": "1.0", "finding_id": finding_id, "artifacts": index}
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in artifacts.items():
            zf.writestr(name, text + "\n")
        zf.writestr("remediation-bundle-manifest.json", json.dumps(manifest, indent=2) + "\n")
    return out_zip


@dataclass(frozen=True, slots=True)
class BundleVerification:
    ok: bool
    reason: str
    mismatches: tuple[str, ...]


def verify_remediation_evidence_bundle(out_zip: Path) -> BundleVerification:
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        if "remediation-bundle-manifest.json" not in names:
            return BundleVerification(False, "missing manifest", ())
        manifest = cast(
            "dict[str, object]",
            json.loads(zf.read("remediation-bundle-manifest.json").decode("utf-8")),
        )
        index = cast("dict[str, str]", manifest.get("artifacts", {}))
        mismatches = [
            name for name, expected in index.items()
            if name not in names or _sha(zf.read(name).decode("utf-8").rstrip("\n")) != expected
        ]
        if mismatches:
            return BundleVerification(False, "artifact hash mismatch", tuple(mismatches))
    return BundleVerification(True, "all remediation artifacts intact", ())


def remediation_acv_reference(repo_root: Path, finding_id: str) -> dict[str, object]:
    proof = build_remediation_proof(repo_root, finding_id)
    return {
        "remediation": {
            "finding_id": finding_id,
            "scanner_source": proof.scanner_source,
            "remediation_proof_id": proof.proof_id,
            "remediation_proof_hash": _sha(json.dumps(proof.to_dict(), sort_keys=True)),
            "decision": proof.decision,
            "verified": verify_remediation_proof(proof),
        }
    }


def remediation_ai_sbom_summary(repo_root: Path, finding_id: str) -> dict[str, object]:
    proof = build_remediation_proof(repo_root, finding_id)
    finding = load_record(repo_root, "findings", finding_id)
    category = (
        str(cast("dict[str, object]", finding).get("category", "unknown"))
        if isinstance(finding, dict) else "unknown"
    )
    return {
        "remediation": {
            "finding_id": finding_id,
            "finding_category": category,
            "scanner_source": proof.scanner_source,
            "decision": proof.decision,
            "reason_codes": list(proof.reason_codes),
        }
    }
