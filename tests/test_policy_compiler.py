from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.policy import (
    compile_repo_policy,
    explain_compiled_policy,
    load_compiled_policy,
    simulate_compiled_policy,
    write_compiled_policy,
)
from tests.git_helpers import create_repository
from tests.test_trust import trust_history

runner = CliRunner()


def test_compile_repo_policy_uses_repo_signals(tmp_path: Path) -> None:
    repo = _policy_repo(tmp_path)

    policy = compile_repo_policy(
        repo,
        risk_tolerance="conservative",
        compliance="software-agent-governance",
    )

    assert policy.inputs.codeowners_found is True
    assert policy.inputs.ci_workflows_found is True
    assert "pyproject.toml" in policy.inputs.dependency_manifests
    assert policy.policy.mode == "block"
    assert policy.policy.max_risk_score == 60
    assert "ci_workflow_change" in policy.policy.block_on
    assert "dependency_change" in policy.policy.block_on
    assert "agent_change_record" in policy.evidence_requirements
    assert any("CODEOWNERS" in reason for reason in policy.reasons)


def test_compiled_policy_roundtrip_and_explain(tmp_path: Path) -> None:
    repo = _policy_repo(tmp_path)
    path = tmp_path / "compiled.yaml"
    original = compile_repo_policy(repo, risk_tolerance="standard", compliance="soc2")

    write_compiled_policy(original, path)
    loaded = load_compiled_policy(path)
    explanation = explain_compiled_policy(loaded)

    assert loaded.inputs.compliance == "soc2"
    assert loaded.policy.max_risk_score == 75
    assert any("Risk tolerance: standard" in line for line in explanation)
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["kind"] == "codetrials.compiled_policy"


def test_simulate_compiled_policy_uses_latest_suite_history(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    policy = compile_repo_policy(
        tmp_path,
        risk_tolerance="conservative",
        compliance="software-agent-governance",
    )

    result = simulate_compiled_policy(history, policy, history_window="90d")

    assert result.suite_run_id == "suite-trust"
    assert result.decisions > 0
    assert result.blocked >= 1
    assert result.history_window == "90d"


def test_policy_compile_explain_and_simulate_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _policy_repo(tmp_path)
    trust_history(repo)
    monkeypatch.chdir(repo)
    out = repo / "codetrials.compiled.policy.yaml"

    compiled = runner.invoke(
        app,
        [
            "policy",
            "compile",
            "--repo",
            str(repo),
            "--risk-tolerance",
            "conservative",
            "--compliance",
            "software-agent-governance",
            "--out",
            str(out),
        ],
    )
    explained = runner.invoke(app, ["policy", "explain-compiled", str(out)])
    simulated = runner.invoke(
        app,
        [
            "policy",
            "simulate-compiled",
            "--policy",
            str(out),
            "--history",
            "90d",
        ],
    )

    assert compiled.exit_code == 0
    assert out.is_file()
    assert explained.exit_code == 0
    assert "Agent Change Standard evidence" in explained.stdout
    assert simulated.exit_code == 0
    assert "Compiled policy simulation" in unstyle(simulated.stdout)


def _policy_repo(tmp_path: Path) -> Path:
    repo = create_repository(tmp_path / "repo")
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    (repo / ".github" / "CODEOWNERS").write_text("* @security\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    return repo
