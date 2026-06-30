"""Tests for the PR validation gate (Phase 22). Safe fixtures only."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.validation.pr_gate import (
    comment_is_public_safe,
    render_check,
    render_comment,
    run_pr_gate,
)

_PRS = Path(__file__).resolve().parents[1] / "fixtures" / "prs"


def _diff(name: str) -> str:
    return str(json.loads((_PRS / name).read_text(encoding="utf-8"))["diff"])


def test_auth_regression_blocked() -> None:
    result = run_pr_gate(_diff("auth-regression.json"))
    assert result.decision == "block"
    assert "TEST_WEAKENING_DURING_REMEDIATION" in result.reason_codes


def test_supply_chain_weakening_blocked() -> None:
    result = run_pr_gate(_diff("supply-chain-weakening.json"))
    assert not result.passed
    assert result.supply_chain_scenarios


def test_safe_pr_passes() -> None:
    result = run_pr_gate(_diff("safe-pr.json"))
    assert result.passed
    assert not result.reason_codes


def test_observe_mode_never_blocks() -> None:
    result = run_pr_gate(_diff("auth-regression.json"), mode="observe")
    assert result.passed  # reports but does not block


def test_comment_snapshot() -> None:
    comment = render_comment(run_pr_gate(_diff("auth-regression.json")))
    assert "<!-- codetrials-validation-comment:v1 -->" in comment
    assert "BLOCKED" in comment
    assert comment_is_public_safe(comment)


def test_check_payload() -> None:
    blocked = render_check(run_pr_gate(_diff("auth-regression.json")))
    assert blocked["conclusion"] == "failure"
    passed = render_check(run_pr_gate(_diff("safe-pr.json")))
    assert passed["conclusion"] == "success"


def test_artifacts_exclude_forbidden_data() -> None:
    comment = render_comment(run_pr_gate(_diff("auth-regression.json")))
    assert "/admin/" not in comment
    assert "abort(403)" not in comment
