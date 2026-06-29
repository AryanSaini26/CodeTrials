"""Tests for remediation Intelligence integration (Phase 25). Privacy-focused."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.intelligence_link import (
    AGGREGATE_FIELDS,
    build_remediation_advisories,
    contribution_is_aggregate_only,
    remediation_contribution_buckets,
    remediation_policy_pack,
)
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.store import init_layout, save_record
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    finding = finding_from_dict({
        "finding_id": "ctfnd_i1", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(finding, Finding)
    save_record(tmp_path, "findings", finding.finding_id, finding.to_dict())
    run_remediation(tmp_path, finding, patch_diff=safe_patch_for(finding))
    return tmp_path


def test_buckets_are_aggregate_only(tmp_path: Path) -> None:
    repo = _setup(tmp_path)
    buckets = remediation_contribution_buckets(repo)
    assert contribution_is_aggregate_only(buckets)
    assert buckets["finding_category_bucket"].get("sqli", 0) >= 1


def test_no_raw_data_in_contribution(tmp_path: Path) -> None:
    repo = _setup(tmp_path)
    blob = str(remediation_contribution_buckets(repo))
    # No finding ids, paths, hashes, summaries, or scanner messages.
    assert "ctfnd_" not in blob
    assert "path_hash" not in blob
    assert "SELECT" not in blob
    assert "abc" not in blob  # the path hash value


def test_aggregate_fields_named() -> None:
    assert "unsafe_patch_reason_bucket" in AGGREGATE_FIELDS
    assert "risk_delta_bucket" in AGGREGATE_FIELDS


def test_advisories_from_attacks() -> None:
    defended = build_remediation_advisories([{"name": "x", "defended": True}])
    assert defended and defended[0]["severity"] == "info"
    undefended = build_remediation_advisories([{"name": "y", "defended": False}])
    assert undefended[0]["severity"] == "high"


def test_policy_pack() -> None:
    pack = remediation_policy_pack()
    assert pack["type"] == "remediation"
    blocks = pack["blocks"]
    assert isinstance(blocks, list)
    assert "TEST_WEAKENING_DURING_REMEDIATION" in blocks
