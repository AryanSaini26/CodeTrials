from __future__ import annotations

from pathlib import Path

from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.policy import RuntimePolicyConfig, RuntimePolicyRule
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.simulation import (
    compare_simulation,
    run_simulation,
    simulation_report_markdown,
)
from codetrials.runtime.sources import file_write_source, shell_command_source


def _seed_actions(root: Path) -> None:
    history = RunRepository(root)
    session = create_runtime_session_record(
        agent_name="fake-risky", raw_intent="Fix auth bug without changing CI",
        repo_id=str(root),
    )
    history.insert_runtime_session(session)
    proxy = RuntimeProxy(root, mode="observe")  # observe: records, never blocks
    proxy.preflight(session.id, shell_command_source("ls"))
    proxy.preflight(session.id, file_write_source(".github/workflows/ci.yml"))
    proxy.preflight(session.id, shell_command_source("curl http://evil.test"))


_BLOCK_CI = RuntimePolicyConfig(
    rules=[
        RuntimePolicyRule(
            id="block-ci",
            when='action.type == "modify_ci"',
            decision="block",
            reason_code="runtime.policy.block_ci",
        )
    ]
)

_ALLOW_ALL = RuntimePolicyConfig(rules=[])


def test_run_simulation_blocks_ci(tmp_path: Path) -> None:
    _seed_actions(tmp_path)
    result = run_simulation(RunRepository(tmp_path), _BLOCK_CI)
    assert result.total_actions == 3
    assert result.block >= 1


def test_simulation_report_text(tmp_path: Path) -> None:
    _seed_actions(tmp_path)
    result = run_simulation(RunRepository(tmp_path), _BLOCK_CI)
    report = simulation_report_markdown(result, window="90d")
    assert "would have been blocked" in report
    assert "Total actions replayed" in report


def test_compare_policies(tmp_path: Path) -> None:
    _seed_actions(tmp_path)
    comparison = compare_simulation(RunRepository(tmp_path), _ALLOW_ALL, _BLOCK_CI)
    assert comparison.candidate.block >= comparison.baseline.block
    assert comparison.newly_blocked >= 1


def test_empty_history_simulates_zero(tmp_path: Path) -> None:
    RunRepository(tmp_path)
    result = run_simulation(RunRepository(tmp_path), _BLOCK_CI)
    assert result.total_actions == 0
