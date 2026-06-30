"""Tests for injection validation (Phase 13). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.store import init_layout
from codetrials.remediation.store import init_layout as rem_init
from codetrials.remediation.store import save_record as rem_save
from codetrials.validation.category_run import category_report_html, run_category


def _finding(repo: Path, category: str) -> None:
    rem_init(repo)
    rem_save(repo, "findings", f"ctfnd_{category}", {
        "finding_id": f"ctfnd_{category}", "source": "codeql", "category": category,
        "severity": "high", "confidence": "high", "file_category": "source",
        "path_hash": "x", "line_bucket": "1-50", "public_safe_summary": category,
        "created_at": "t",
    })


def test_sqli_validated_with_finding(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    _finding(tmp_path, "sqli")
    result = run_category(tmp_path, "sqli")
    assert any(r.reason_code == "INJECTION_VALIDATED" for r in result.results)


def test_sqli_not_reproduced_without_finding(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    result = run_category(tmp_path, "sqli")
    assert not result.validated


def test_report_excludes_payloads(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    _finding(tmp_path, "sqli")
    result = run_category(tmp_path, "sqli")
    html = category_report_html("sqli", result)
    assert "Injection" in html
    assert "OR '1'='1" not in html
    assert "SELECT" not in html
