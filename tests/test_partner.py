from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from codetrials.benchmark import build_benchmark_report, report_to_dict
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.partner import (
    anonymize,
    build_partner_report_html,
    collect_repo_info_template,
    init_partner,
    load_partner,
)
from codetrials.results import RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-p", suite_name="Acme", suite_path="suite.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="2026-01-01T00:00:00", finished_at="2026-01-01T01:00:00",
            status="passed", total_runs=2, passed_runs=2, failed_runs=0, blocked_runs=0,
            error_runs=0, average_score=85, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    status: RunStatus = "passed"
    for attempt in (1, 2):
        history.insert_agent_run(
            "suite-p",
            replace(
                base, run_id=f"claude-{attempt}", suite_run_id="suite-p", agent_name="claude",
                task_id="fix", attempt=attempt, status=status,
                estimated_cost_usd=0.02, cost_available=True, task_tags=("bugfix",),
            ),
        )
    return history


def test_init_partner_creates_workspace(tmp_path: Path) -> None:
    workspace = init_partner(tmp_path, "acme")
    assert workspace.directory.is_dir()
    assert (workspace.directory / "partner.json").is_file()
    assert (workspace.directory / "REPO-INFO.md").is_file()
    assert load_partner(tmp_path, "acme") is not None


def test_init_partner_rejects_bad_name(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        init_partner(tmp_path, "Acme Inc!")


def test_collect_repo_info_template_has_checklist() -> None:
    template = collect_repo_info_template("acme")
    assert "Which agents do you use" in template


def test_delivery_checklist() -> None:
    from codetrials.partner import delivery_checklist

    text = delivery_checklist()
    assert "Delivery checklist" in text
    assert "Anonymized export reviewed" in text


def test_partner_report_html_has_sections(tmp_path: Path) -> None:
    html_report = build_partner_report_html(_history(tmp_path), "suite-p", "Acme")
    assert "Executive summary" in html_report
    assert "Agent routing recommendations" in html_report
    assert "Next 30-day rollout plan" in html_report
    assert "claude" in html_report


def test_anonymize_strips_identifying_fields() -> None:
    payload = {
        "repo": "acme/private",
        "summary": {"suite_name": "Acme", "artifact_directory": "/home/u/secret"},
        "note": "token AKIA1234567890ABCDEF",
        "agents": [{"agent_name": "claude", "author": "alice"}],
    }
    cleaned = cast("dict[str, object]", anonymize(payload))
    assert cleaned["repo"] == "[redacted]"
    summary = cast("dict[str, object]", cleaned["summary"])
    assert summary["artifact_directory"] == "[redacted]"
    assert "AKIA1234567890ABCDEF" not in str(cleaned["note"])
    agents = cast("list[dict[str, object]]", cleaned["agents"])
    assert agents[0]["agent_name"] == "claude"  # agent names are kept
    assert agents[0]["author"] == "[redacted]"


def test_anonymized_benchmark_report_keeps_metrics(tmp_path: Path) -> None:
    data = report_to_dict(build_benchmark_report(_history(tmp_path), "suite-p"))
    cleaned = cast("dict[str, object]", anonymize(data))
    assert cleaned["suite_name"] == "Acme"
    assert "agents" in cleaned
