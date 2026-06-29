"""Tests for remediation evidence/ACV/AI-SBOM integration (Phase 23)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from codetrials.remediation.evidence_link import (
    build_remediation_evidence_bundle,
    collect_remediation_artifacts,
    remediation_acv_reference,
    remediation_ai_sbom_summary,
    verify_remediation_evidence_bundle,
)
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.store import init_layout, save_finding_artifact, save_record
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _setup(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    finding = finding_from_dict({
        "finding_id": "ctfnd_ev1", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(finding, Finding)
    save_record(tmp_path, "findings", finding.finding_id, finding.to_dict())
    result = run_remediation(tmp_path, finding, patch_diff=safe_patch_for(finding))
    save_record(tmp_path, "verification", f"{finding.finding_id}-risk-delta",
                result.risk_delta.to_dict())
    save_finding_artifact(tmp_path, finding.finding_id, "attempt-latest.json",
                          result.attempt.to_dict())
    return tmp_path, finding.finding_id


def test_bundle_includes_artifacts(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    out = tmp_path / "bundle.zip"
    build_remediation_evidence_bundle(repo, finding_id, out)
    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
    assert "remediation-proof.json" in names
    assert "exploitability-proof.json" in names
    assert "verification-report.json" in names


def test_bundle_verifies(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    out = tmp_path / "bundle.zip"
    build_remediation_evidence_bundle(repo, finding_id, out)
    assert verify_remediation_evidence_bundle(out).ok


def test_tampered_bundle_fails(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    out = tmp_path / "bundle.zip"
    build_remediation_evidence_bundle(repo, finding_id, out)
    with zipfile.ZipFile(out) as zf:
        contents = {n: zf.read(n) for n in zf.namelist()}
    contents["verification-report.json"] = b'{"tampered": true}\n'
    with zipfile.ZipFile(out, "w") as zf:
        for name, data in contents.items():
            zf.writestr(name, data)
    result = verify_remediation_evidence_bundle(out)
    assert not result.ok


def test_acv_reference(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    ref = remediation_acv_reference(repo, finding_id)
    assert ref["remediation"]["verified"] is True  # type: ignore[index]
    assert ref["remediation"]["decision"] == "verified_fix"  # type: ignore[index]


def test_ai_sbom_summary(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    summary = remediation_ai_sbom_summary(repo, finding_id)
    assert summary["remediation"]["finding_category"] == "sqli"  # type: ignore[index]


def test_artifacts_public_safe(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    blob = json.dumps(collect_remediation_artifacts(repo, finding_id))
    assert "SELECT * FROM" not in blob
