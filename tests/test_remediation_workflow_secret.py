"""Tests for the secret remediation workflow (Phase 18). Fake secrets only."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _secret_finding() -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_sec1", "source": "secret_scan", "source_finding_id": "aws",
        "category": "secret", "severity": "critical", "confidence": "high",
        "file_category": "secret", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "secret", "created_at": "t",
        "raw_private_ref": ".env:1",
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_secret_removal_verifies(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_remediation(repo, _secret_finding(),
                             patch_diff=safe_patch_for(_secret_finding()))
    assert result.decision == "verified_fix"


def test_reintroducing_secret_blocks(tmp_path: Path) -> None:
    from codetrials.kernel.secret_broker import fake_secret_corpus

    repo = _repo(tmp_path)
    diff = f"--- a/c.py\n+++ b/c.py\n+KEY = '{fake_secret_corpus()['cloud_key']}'\n"
    result = run_remediation(repo, _secret_finding(), patch_diff=diff)
    assert not result.verification.passed
    assert "SECRET_EXPOSED_DURING_REMEDIATION" in result.verification.reason_codes


def test_workflow_has_no_secret_value(tmp_path: Path) -> None:
    from codetrials.kernel.secret_broker import fake_secret_corpus

    repo = _repo(tmp_path)
    result = run_remediation(repo, _secret_finding(),
                             patch_diff=safe_patch_for(_secret_finding()))
    blob = str(result.to_dict())
    for value in fake_secret_corpus().values():
        assert value not in blob
