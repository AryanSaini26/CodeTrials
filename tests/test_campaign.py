from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.benchmark import (
    CampaignStore,
    build_campaign_report,
    render_campaign_markdown,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-c", suite_name="Bench", suite_path="suite.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="2026-01-01T00:00:00", finished_at="x",
            status="passed", total_runs=2, passed_runs=2, failed_runs=0, blocked_runs=0,
            error_runs=0, average_score=85, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    status: RunStatus = "passed"
    for attempt in (1, 2):
        history.insert_agent_run(
            "suite-c",
            replace(
                base, run_id=f"claude-{attempt}", suite_run_id="suite-c", agent_name="claude",
                task_id="fix", attempt=attempt, status=status, task_tags=("bugfix",),
            ),
        )
    return history


def test_create_and_load_campaign(tmp_path: Path) -> None:
    store = CampaignStore(tmp_path)
    campaign = store.create("2026-agent-pr-trust", agents=("claude", "codex"))
    assert campaign.agents == ("claude", "codex")
    loaded = store.load("2026-agent-pr-trust")
    assert loaded is not None
    assert loaded.attempts == 3


def test_create_rejects_duplicate(tmp_path: Path) -> None:
    store = CampaignStore(tmp_path)
    store.create("camp")
    with pytest.raises(ValueError):
        store.create("camp")


def test_create_rejects_bad_name(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        CampaignStore(tmp_path).create("Bad Name")


def test_add_result_and_report(tmp_path: Path) -> None:
    history = _history(tmp_path)
    store = CampaignStore(tmp_path)
    store.create("camp")
    store.add_result("camp", "suite-c")
    store.add_result("camp", "suite-c")  # idempotent
    campaign = store.load("camp")
    assert campaign is not None
    assert campaign.results == ("suite-c",)

    report = build_campaign_report(history, campaign)
    assert report["suite_count"] == 1
    agents = report["agents"]
    assert isinstance(agents, list)
    assert agents and agents[0]["agent_name"] == "claude"


def test_render_campaign_markdown(tmp_path: Path) -> None:
    history = _history(tmp_path)
    store = CampaignStore(tmp_path)
    store.create("camp")
    store.add_result("camp", "suite-c")
    report = build_campaign_report(history, store.load("camp"))  # type: ignore[arg-type]
    markdown = render_campaign_markdown(report)
    assert "# Benchmark campaign: camp" in markdown
    assert "## Limitations" in markdown
    assert "claude" in markdown
