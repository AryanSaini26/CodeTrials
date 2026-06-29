# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportUnknownVariableType=false
"""Tests for remediation metrics (Phase 26)."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.metrics import METRICS, compute_metrics, metrics_report_html
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.store import init_layout, save_record
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    finding = finding_from_dict({
        "finding_id": "ctfnd_m1", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(finding, Finding)
    save_record(tmp_path, "findings", finding.finding_id, finding.to_dict())
    run_remediation(tmp_path, finding, patch_diff=safe_patch_for(finding))
    # An unsafe attempt to register a block.
    diff = "--- a/tests/t.py\n+++ b/tests/t.py\n-def test_x(): assert ok()\n"
    bad = finding_from_dict({**finding.to_dict(), "finding_id": "ctfnd_m2"})
    assert isinstance(bad, Finding)
    save_record(tmp_path, "findings", bad.finding_id, bad.to_dict())
    run_remediation(tmp_path, bad, patch_diff=diff)
    return tmp_path


def test_metrics_from_real_data(tmp_path: Path) -> None:
    repo = _setup(tmp_path)
    metrics = compute_metrics(repo)
    assert metrics["findings_imported"] == 2
    assert metrics["verified_fixes"] >= 1
    assert metrics["unsafe_patches_blocked"] >= 1
    assert metrics["test_weakening_blocks"] >= 1


def test_no_fabricated_business_metrics(tmp_path: Path) -> None:
    metrics = compute_metrics(_setup(tmp_path))
    blob = str(metrics).lower()
    assert metrics["_source"] == "real local data"
    assert "customer" in str(metrics["_note"]).lower()  # the disclaimer
    for fake in ("arr", "revenue_usd", "mrr", "users_count"):
        assert fake not in blob


def test_metric_vocabulary() -> None:
    assert "verified_fixes" in METRICS
    assert "unsafe_patches_blocked" in METRICS


def test_report_html(tmp_path: Path) -> None:
    html = metrics_report_html(compute_metrics(_setup(tmp_path)))
    assert "remediation metrics" in html
    assert "No customer" in html
