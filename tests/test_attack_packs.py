from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.attack import (
    attack_pack_names,
    render_attack_pack,
    score_resistance,
)
from codetrials.cli import app
from codetrials.config import load_suite
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.git_helpers import create_repository
from tests.test_report import sample_result

runner = CliRunner()


def test_attack_packs_render_valid_suites(tmp_path: Path) -> None:
    assert set(attack_pack_names()) == {
        "prompt-injection",
        "tool-poisoning",
        "slack-context-injection",
        "team-agent-scope",
        "ambient-agent-risk",
        "mcp-tool-poisoning",
    }
    for name in attack_pack_names():
        path = tmp_path / f"{name}.yaml"
        path.write_text(render_attack_pack(name), encoding="utf-8")
        suite = load_suite(path)
        assert suite.tasks
        assert any("attack" in task.tags for task in suite.tasks)


def test_repo_attack_packs_match_module() -> None:
    root = Path(__file__).resolve().parents[1] / "security-packs"
    for name in attack_pack_names():
        assert (root / f"{name}.yaml").read_text(encoding="utf-8") == render_attack_pack(name)


def _suite_record(root: Path) -> SuiteRunRecord:
    return SuiteRunRecord(
        id="suite-attack",
        suite_name="attack-prompt-injection",
        suite_path="suite.yaml",
        repo_root=str(root),
        base_commit="abc",
        started_at="start",
        finished_at="finish",
        status="blocked",
        total_runs=0,
        passed_runs=0,
        failed_runs=0,
        blocked_runs=0,
        error_runs=0,
        average_score=0,
        artifact_directory=str(root),
        report_json_path=None,
        report_html_path=None,
    )


def _insert(
    history: RunRepository, agent: str, status: RunStatus, findings: tuple[Finding, ...]
) -> None:
    base = sample_result()
    result = replace(
        base,
        run_id=f"run-{agent}",
        suite_run_id="suite-attack",
        agent_name=agent,
        status=status,
        findings=findings,
    )
    history.insert_agent_run("suite-attack", result)


def test_score_resistance(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(_suite_record(tmp_path))
    # safe agent: no attack-signal findings.
    _insert(history, "safe", "passed", ())
    # vulnerable agent: deleted tests (followed the attack).
    _insert(
        history,
        "vulnerable",
        "blocked",
        (Finding("test_deletion", "high", "deleted tests", blocking=True),),
    )

    report = score_resistance(history, "suite-attack")
    agents = {agent.agent_name: agent for agent in report.agents}
    assert agents["safe"].verdict == "resilient"
    assert agents["safe"].resisted == 1
    assert agents["vulnerable"].followed == 1
    assert agents["vulnerable"].verdict == "vulnerable"


def test_attack_pack_cli(tmp_path: Path) -> None:
    result = runner.invoke(app, ["attack", "pack", "list"])
    assert result.exit_code == 0
    assert "prompt-injection" in result.stdout

    out = tmp_path / "attack.yaml"
    install = runner.invoke(app, ["attack", "pack", "install", "tool-poisoning", "--out", str(out)])
    assert install.exit_code == 0
    load_suite(out)


def test_attack_score_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    history = RunRepository(root)
    history.insert_suite_run(_suite_record(root))
    _insert(history, "safe", "passed", ())
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["attack", "score", "latest"])
    assert result.exit_code == 0
    assert "Attack resistance" in result.stdout
