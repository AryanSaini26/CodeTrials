"""Tests for finding dedupe and prioritization (Phase 5)."""

from __future__ import annotations

from codetrials.remediation.dedupe import (
    build_queue,
    dedupe,
    dedupe_signature,
    explain_queue_entry,
    priority_bucket,
    priority_score,
)
from codetrials.remediation.model import finding_from_dict


def _finding(fid: str, **kw: object) -> object:
    base: dict[str, object] = {
        "finding_id": fid, "source": "codeql", "source_finding_id": "rule-1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t",
    }
    base.update(kw)
    return finding_from_dict(base)


def test_duplicate_findings_grouped() -> None:
    a = _finding("ctfnd_a")
    b = _finding("ctfnd_b")  # same signature inputs
    clusters = dedupe([a, b])  # type: ignore[list-item]
    assert len(clusters) == 1
    assert clusters[0].count == 2


def test_distinct_findings_not_grouped() -> None:
    a = _finding("ctfnd_a", category="sqli")
    b = _finding("ctfnd_b", category="xss", path_hash="def")
    clusters = dedupe([a, b])  # type: ignore[list-item]
    assert len(clusters) == 2


def test_signature_stable() -> None:
    assert dedupe_signature(_finding("x")) == dedupe_signature(_finding("y"))  # type: ignore[arg-type]


def test_priority_score_and_bucket() -> None:
    critical = _finding("c", severity="critical", category="rce", file_category="ci")
    low = _finding("l", severity="low", confidence="low", category="unknown",
                   file_category="test")
    assert priority_score(critical) > priority_score(low)  # type: ignore[arg-type]
    assert priority_bucket(priority_score(critical)) in ("high", "critical")  # type: ignore[arg-type]
    assert priority_bucket(priority_score(low)) == "low"  # type: ignore[arg-type]


def test_queue_sorted_and_deduped() -> None:
    findings = [
        _finding("ctfnd_a", severity="critical", category="rce"),
        _finding("ctfnd_b", severity="critical", category="rce"),  # dup of a
        _finding("ctfnd_c", severity="low", category="unknown", path_hash="z"),
    ]
    queue = build_queue(findings)  # type: ignore[arg-type]
    assert len(queue) == 2  # a/b deduped
    assert queue[0].score >= queue[-1].score


def test_explain_is_readable_and_safe() -> None:
    text = explain_queue_entry(_finding("ctfnd_a"))  # type: ignore[arg-type]
    assert "priority" in text
    assert "/" not in text  # no raw paths
