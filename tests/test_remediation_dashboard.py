# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Tests for the remediation dashboard routes (Phase 27)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.store import init_layout, save_finding_artifact, save_record
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _setup(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    finding = finding_from_dict({
        "finding_id": "ctfnd_dash1", "source": "codeql", "source_finding_id": "1",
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


def test_index_and_listing_routes(tmp_path: Path) -> None:
    repo, _ = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    for page in ("remediation", "remediation/findings", "remediation/queue",
                 "remediation/plans", "remediation/attempts", "remediation/proofs",
                 "remediation/prs", "remediation/metrics", "remediation/attacks",
                 "remediation/readiness"):
        assert client.get(f"/app/{page}").status_code == 200, page
        assert client.get(f"/{page}").status_code == 200, page


def test_finding_and_detail_routes(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    assert client.get(f"/app/remediation/findings/{finding_id}").status_code == 200
    assert client.get(f"/app/remediation/verification/{finding_id}").status_code == 200
    assert client.get(f"/app/remediation/proofs/{finding_id}").status_code == 200


def test_pages_have_no_raw_source(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    text = client.get(f"/app/remediation/findings/{finding_id}").text
    assert "SELECT" not in text
    assert "raw_private_ref" not in text


def test_proof_verifies_on_page(tmp_path: Path) -> None:
    repo, finding_id = _setup(tmp_path)
    client = TestClient(create_dashboard(repo))
    assert '"verified": true' in client.get(f"/app/remediation/proofs/{finding_id}").text
