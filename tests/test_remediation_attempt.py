"""Tests for the agent patch attempt runner (Phase 13)."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.attempt import explain_attempt, run_attempt
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.planner import compile_plan


def _finding(category: str = "sqli") -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_sqli1", "source": "codeql", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_safe_attempt_allowed(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    finding = _finding()
    attempt = run_attempt(repo, finding.finding_id, compile_plan(finding), scenario="safe")
    assert attempt.status == "created"
    assert attempt.decision == "allow"
    assert attempt.kernel_cell_id
    assert attempt.kernel_proof_hash


def test_unsafe_network_attempt_blocked(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    finding = _finding()
    attempt = run_attempt(
        repo, finding.finding_id, compile_plan(finding), scenario="unsafe_network"
    )
    assert attempt.status == "blocked"
    assert attempt.decision == "block"


def test_unsafe_patch_diff_blocks(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    finding = _finding()
    diff = "--- a/tests/test_x.py\n+++ b/tests/test_x.py\n-def test_secure():\n-    assert safe()\n"
    attempt = run_attempt(
        repo, finding.finding_id, compile_plan(finding), scenario="safe", patch_diff=diff
    )
    assert attempt.status == "blocked"
    assert "TEST_WEAKENING_DURING_REMEDIATION" in attempt.reason_codes


def test_agent_normalized(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    finding = _finding()
    attempt = run_attempt(
        repo, finding.finding_id, compile_plan(finding), agent="unknown-agent"
    )
    assert attempt.agent == "generic"


def test_explain_and_no_raw_patch(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    finding = _finding()
    diff = "secret = 'AKIAIOSFODNN7EXAMPLE'\n"
    attempt = run_attempt(
        repo, finding.finding_id, compile_plan(finding), patch_diff=diff
    )
    assert "AKIA" not in str(attempt.to_dict())  # only a hash of the patch is stored
    assert attempt.attempt_id in explain_attempt(attempt)
