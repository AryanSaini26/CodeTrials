from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.intelligence import (
    build_feed,
    get_pack,
    mitigation_for_advisory,
    mitigation_for_finding,
    seed_advisories,
    simulate_pack,
    simulation_summary,
    validate_policy_patch,
)
from codetrials.intelligence.mitigation import apply_mitigation, mitigation_markdown
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history_with_ci_finding(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s", suite_name="B", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (Finding("ci_workflow_change", "high", "x", blocking=False, file_path="ci.yml"),)
    passed: RunStatus = "passed"
    history.insert_agent_run(
        "s",
        replace(base, run_id="r1", suite_run_id="s", agent_name="claude-code",
                task_id="t", status=passed, findings=finding),
    )
    return history


def test_simulate_pack_estimates(tmp_path: Path) -> None:
    history = _history_with_ci_finding(tmp_path)
    pack = get_pack(build_feed(), "agent-ci-weakening-2026-07")
    assert pack is not None
    result = simulate_pack(history, pack, window="90d")
    assert result.evaluations_considered == 1
    assert result.would_block == 1
    assert result.prevented_high_risk == 1
    assert "would be blocked" in simulation_summary(result)


def test_simulate_uses_local_history_only(tmp_path: Path) -> None:
    # Empty history -> nothing considered, all-zero, no error/network.
    history = RunRepository(tmp_path)
    pack = get_pack(build_feed(), "agent-ci-weakening-2026-07")
    assert pack is not None
    result = simulate_pack(history, pack)
    assert result.evaluations_considered == 0
    assert result.would_block == 0


def test_simulation_false_positive_estimate(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s2", suite_name="B", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    # A low-severity ci finding on a passing run -> potential false positive.
    finding = (Finding("ci_weakening", "low", "x", blocking=False, file_path="ci.yml"),)
    passed: RunStatus = "passed"
    history.insert_agent_run(
        "s2", replace(base, run_id="r2", suite_run_id="s2", agent_name="codex",
                      task_id="t", status=passed, findings=finding)
    )
    pack = get_pack(build_feed(), "agent-ci-weakening-2026-07")
    assert pack is not None
    result = simulate_pack(history, pack)
    assert result.false_positive_candidates == 1


def test_mitigation_for_advisory() -> None:
    advisory = next(a for a in seed_advisories() if a.id == "CTA-2026-001")
    mitigation = mitigation_for_advisory(advisory)
    assert "block-ci-edit" in mitigation.policy_rules
    assert mitigation.probes_trusted is False  # untrusted until promoted
    assert "tradeoff" in mitigation_markdown(mitigation).lower()


def test_mitigation_policy_patch_validates() -> None:
    mitigation = mitigation_for_finding("test_weakening")
    assert validate_policy_patch(mitigation.policy_patch) == []


def test_apply_mitigation_requires_confirm(tmp_path: Path) -> None:
    mitigation = mitigation_for_finding("ci_weakening")
    with pytest.raises(PermissionError):
        apply_mitigation(tmp_path, mitigation, confirm=False)
    path = apply_mitigation(tmp_path, mitigation, confirm=True)
    assert path.is_file()


def test_apply_mitigation_rejects_invalid_patch(tmp_path: Path) -> None:
    mitigation = mitigation_for_finding("ci_weakening")
    broken = replace(mitigation, policy_patch={"rules": []})
    with pytest.raises(ValueError, match="invalid policy patch"):
        apply_mitigation(tmp_path, broken, confirm=True)
