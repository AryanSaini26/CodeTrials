"""Tests for path-traversal / file-access validation (Phase 14). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.store import init_layout
from codetrials.remediation.store import init_layout as rem_init
from codetrials.remediation.store import save_record as rem_save
from codetrials.validation.category_run import category_report_html, run_category


def _repo(tmp_path: Path, *, with_finding: bool) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    if with_finding:
        rem_init(tmp_path)
        rem_save(tmp_path, "findings", "ctfnd_pt", {
            "finding_id": "ctfnd_pt", "source": "codeql", "category": "path_traversal",
            "severity": "high", "confidence": "high", "file_category": "source",
            "path_hash": "x", "line_bucket": "1-50", "public_safe_summary": "pt",
            "created_at": "t",
        })
    return tmp_path


def test_path_traversal_validated(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=True), "path_traversal")
    assert any(r.reason_code == "PATH_TRAVERSAL_VALIDATED" for r in result.results)


def test_secure_not_reproduced(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=False), "path_traversal")
    assert not result.validated


def test_report_excludes_fake_secret(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=True), "path_traversal")
    html = category_report_html("path_traversal", result)
    assert "Path traversal" in html
    assert "AKIA" not in html
    assert "/etc/" not in html
