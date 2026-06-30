"""Tests for the release policy compiler (Phase 8)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.policy import (
    compile_policy,
    explain_policy,
    load_policy,
    policy_to_yaml,
    simulate_policy,
    validate_policy,
)

_HISTORY = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "release-history.json")
    .read_text(encoding="utf-8")
)["releases"]


def test_compile_and_validate(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path)
    assert validate_policy(policy) == []
    assert "required_evidence" in policy
    assert "sensitive_domains" in policy


def test_yaml_roundtrip(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path)
    path = tmp_path / "p.yaml"
    path.write_text(policy_to_yaml(policy), encoding="utf-8")
    assert validate_policy(load_policy(path)) == []


def test_invalid_strategy_detected(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path)
    domains = policy["sensitive_domains"]
    assert isinstance(domains, dict)
    domains["payments"] = {"strategy": "yolo", "approval_required": True}
    problems = validate_policy(policy)
    assert any("invalid strategy" in p for p in problems)


def test_repo_override(tmp_path: Path) -> None:
    (tmp_path / ".codetrials").mkdir()
    (tmp_path / ".codetrials" / "release-policy.yaml").write_text(
        "version: '1.0'\nrollback:\n  required_for: [medium, high, critical]\n",
        encoding="utf-8",
    )
    policy = compile_policy(tmp_path)
    rollback = policy["rollback"]
    assert isinstance(rollback, dict)
    assert "medium" in rollback["required_for"]


def test_explain_every_rule(tmp_path: Path) -> None:
    text = explain_policy(compile_policy(tmp_path))
    assert "Required evidence" in text
    assert "Sensitive domains" in text
    assert "payments" in text
    assert "Rollback required" in text


def test_simulate_conservative(tmp_path: Path) -> None:
    result = simulate_policy(compile_policy(tmp_path), _HISTORY)
    assert result["releases_evaluated"] == len(_HISTORY)
    # high + critical risk releases require a rollback plan.
    assert result["would_require_rollback_plan"] == 3
    assert result["would_block"] == 2
