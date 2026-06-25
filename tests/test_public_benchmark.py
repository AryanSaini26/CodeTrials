from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from codetrials.benchmark import (
    CampaignStore,
    build_campaign_report,
    publish_site,
    render_campaign_html,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-p", suite_name="Bench", suite_path="x", repo_root=str(tmp_path),
            base_commit="a", started_at="s", finished_at="f", status="passed",
            total_runs=1, passed_runs=1, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=85, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    history.insert_agent_run(
        "suite-p",
        replace(base, run_id="claude-1", suite_run_id="suite-p", agent_name="claude",
                task_id="t", status="passed", task_tags=("bugfix",)),
    )
    return history


def test_render_campaign_html() -> None:
    report: dict[str, object] = {"campaign": "2026", "agents": [
        {"agent_name": "claude", "attempts": 3, "pass_rate": 0.9, "trust_score": 80}
    ]}
    page = render_campaign_html(report)
    assert "AI Coding Agent Trust Report" in page
    assert "claude" in page
    assert "Limitations" in page


def test_publish_site(tmp_path: Path) -> None:
    history = _history(tmp_path)
    store = CampaignStore(tmp_path)
    store.create("2026-ai-agent-trust")
    store.add_result("2026-ai-agent-trust", "suite-p")
    report = build_campaign_report(history, store.load("2026-ai-agent-trust"))  # type: ignore[arg-type]
    out = tmp_path / "site"
    site = publish_site(report, out)
    assert set(site.files) == {"index.html", "data.json", "report.md"}
    assert (out / "index.html").is_file()
    data = json.loads((out / "data.json").read_text(encoding="utf-8"))
    assert data["campaign"] == "2026-ai-agent-trust"
