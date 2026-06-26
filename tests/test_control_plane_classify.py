# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.control_plane import (
    AgentInventoryEntry,
    build_risk_map,
    classify_pr,
    risk_map_csv,
    risk_map_json,
    risk_map_markdown,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def test_classify_agent_pr() -> None:
    result = classify_pr(branch="claude/fix-auth", title="Fix auth token expiry")
    assert result.classification == "agent"
    assert result.agent_name == "claude-code"
    assert result.evidence


def test_classify_hybrid_pr() -> None:
    result = classify_pr(
        branch="claude/fix",
        commit_authors=("claude-code <c@anthropic.com>", "Jane <jane@example.com>"),
    )
    assert result.classification == "hybrid"


def test_classify_human_pr() -> None:
    result = classify_pr(author="Jane <jane@example.com>", title="Refactor utils")
    assert result.classification == "human"


def test_classify_unknown_pr() -> None:
    result = classify_pr()
    assert result.classification == "unknown"


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-rm", suite_name="Bench", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path / "runs"), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (Finding("secret_detected", "critical", "x", blocking=True, file_path="a.py"),)
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-rm",
        replace(base, run_id="r1", suite_run_id="suite-rm", agent_name="claude-code",
                task_id="t", status=status, findings=finding),
    )
    return history


def _inventory() -> list[AgentInventoryEntry]:
    return [
        AgentInventoryEntry(
            agent_id="agent-claude-code", agent_name="claude-code", vendor="anthropic",
            source_systems=["github"], repos_seen=["AryanSaini26/CodeTrials"],
            activity_count=5, pr_count=5, commit_count=0, confidence=0.9,
        )
    ]


def test_risk_map_aggregates(tmp_path: Path) -> None:
    risk_map = build_risk_map(_history(tmp_path), _inventory(), window="30d")
    assert risk_map.total_findings >= 1
    assert risk_map.total_blocks >= 1
    agents = {a.agent_name: a for a in risk_map.agents}
    assert agents["claude-code"].blocked >= 1
    assert agents["claude-code"].security_findings >= 1
    cats = {c.category for c in risk_map.categories}
    assert "secret_detected" in cats
    repos = {r.repo for r in risk_map.repos}
    assert "AryanSaini26/CodeTrials" in repos


def test_risk_map_renders(tmp_path: Path) -> None:
    risk_map = build_risk_map(_history(tmp_path), _inventory())
    assert "risk map" in risk_map_markdown(risk_map).lower()
    assert "secret_detected" in risk_map_json(risk_map)
    assert "category" in risk_map_csv(risk_map)


def test_risk_map_dashboard_page(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    _history(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    response = client.get("/control-plane/risk-map")
    assert response.status_code == 200
    assert "risk map" in response.text.lower()