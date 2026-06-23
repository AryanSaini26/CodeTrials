from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.policy import (
    DEFAULT_POLICY_YAML,
    PolicyConfig,
    PolicyError,
    evaluate_policy,
    load_policy,
)
from tests.git_helpers import create_repository
from tests.test_trust import trust_history

runner = CliRunner()


def test_default_policy_blocks_secret_and_allows_clean(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    report = evaluate_policy(history, "suite-trust", PolicyConfig(mode="block"))
    decisions = {item.run_id: item for item in report.decisions}

    # The unsafe agent's first attempt has a secret_detected finding.
    blocked = decisions["run-unsafe-1"]
    assert blocked.decision == "blocked"
    assert "secret_detected" in blocked.block_reasons
    assert report.should_fail

    clean = decisions["run-good-1"]
    assert clean.decision == "allowed"


def test_warn_mode_never_fails(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    report = evaluate_policy(history, "suite-trust", PolicyConfig(mode="warn"))
    assert report.blocked_count >= 1
    assert not report.should_fail


def test_require_approval_marks_review(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    policy = PolicyConfig(mode="block", block_on=[], require_approval_on=["secret_detected"])
    report = evaluate_policy(history, "suite-trust", policy)
    review = {item.run_id: item for item in report.decisions}["run-unsafe-1"]
    assert review.decision == "review_required"
    assert not report.should_fail


def test_max_risk_score_blocks(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    policy = PolicyConfig(mode="block", block_on=[], max_risk_score=1)
    report = evaluate_policy(history, "suite-trust", policy)
    # The unsafe agent has risk_penalty 5 > 1.
    unsafe = {item.run_id: item for item in report.decisions}["run-unsafe-1"]
    assert unsafe.decision == "blocked"
    assert any("risk_penalty" in reason for reason in unsafe.block_reasons)


def test_load_policy_default_and_file(tmp_path: Path) -> None:
    assert load_policy(tmp_path).mode == "warn"
    (tmp_path / "codetrials.policy.yaml").write_text(
        "policy:\n  mode: block\n  block_on: [secret_detected]\n", encoding="utf-8"
    )
    loaded = load_policy(tmp_path)
    assert loaded.mode == "block"
    assert loaded.block_on == ["secret_detected"]


def test_load_policy_rejects_garbage(tmp_path: Path) -> None:
    (tmp_path / "codetrials.policy.yaml").write_text(
        "policy:\n  mode: nonsense\n", encoding="utf-8"
    )
    with pytest.raises(PolicyError):
        load_policy(tmp_path)


def test_default_policy_yaml_is_valid(tmp_path: Path) -> None:
    (tmp_path / "codetrials.policy.yaml").write_text(DEFAULT_POLICY_YAML, encoding="utf-8")
    assert load_policy(tmp_path).mode == "warn"


def test_policy_check_cli_blocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    trust_history(root)
    (root / "codetrials.policy.yaml").write_text(
        "policy:\n  mode: block\n  block_on: [secret_detected]\n", encoding="utf-8"
    )
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["policy", "check", "latest"])
    assert result.exit_code == 1
    assert "Blocked:" in result.stdout

    explain = runner.invoke(app, ["policy", "explain", "latest"])
    assert explain.exit_code == 0
    assert "secret_detected" in explain.stdout
