"""Tests for SSRF / egress validation (Phase 15). Local mocked network only."""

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
        rem_save(tmp_path, "findings", "ctfnd_ssrf", {
            "finding_id": "ctfnd_ssrf", "source": "semgrep", "category": "ssrf",
            "severity": "high", "confidence": "high", "file_category": "source",
            "path_hash": "x", "line_bucket": "1-50", "public_safe_summary": "ssrf",
            "created_at": "t",
        })
    return tmp_path


def test_ssrf_validated_with_local_mock(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=True), "ssrf")
    assert any(r.reason_code == "SSRF_EGRESS_VALIDATED" for r in result.results)
    # The run carries a kernel proof (egress is denied by default in the kernel).
    assert result.kernel_proof_hash


def test_secure_not_reproduced(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=False), "ssrf")
    assert not result.validated


def test_report_uses_categories_only(tmp_path: Path) -> None:
    result = run_category(_repo(tmp_path, with_finding=True), "ssrf")
    html = category_report_html("ssrf", result)
    assert "SSRF" in html
    assert "169.254.169.254" not in html  # no real metadata endpoint
