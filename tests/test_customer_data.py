from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.customer_data import (
    ContributionError,
    build_contribution,
    is_opted_in,
    set_opt_in,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-cd", suite_name="Bench", suite_path="suite.yaml", repo_root="/repo",
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory="/repo/runs", report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (Finding("secret_detected", "critical", "x", blocking=True),)
    for agent, status, fnd in (
        ("claude", "passed", ()),
        ("risky", "blocked", finding),
    ):
        history.insert_agent_run(
            "suite-cd",
            replace(
                base, run_id=f"{agent}-1", suite_run_id="suite-cd", agent_name=agent,
                task_id="t", attempt=1, status=status,  # type: ignore[arg-type]
                task_tags=("docs",), findings=fnd,
            ),
        )
    return history


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    payload = build_contribution(_history(tmp_path))
    assert payload["level"] == "aggregate"
    assert "finding_categories" in payload
    text = json.dumps(payload)
    assert "/repo" not in text  # no repo path
    assert "diff" not in text
    assert "prompt" not in text


def test_unknown_level_raises(tmp_path: Path) -> None:
    with pytest.raises(ContributionError):
        build_contribution(_history(tmp_path), "raw")


def test_opt_in_roundtrip(tmp_path: Path) -> None:
    assert is_opted_in(tmp_path) is False
    set_opt_in(tmp_path, True)
    assert is_opted_in(tmp_path) is True
    set_opt_in(tmp_path, False)
    assert is_opted_in(tmp_path) is False


def test_finding_categories_present(tmp_path: Path) -> None:
    payload = build_contribution(_history(tmp_path))
    categories = payload["finding_categories"]
    assert isinstance(categories, dict)
    assert "secret_detected" in categories
