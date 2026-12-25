from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from codetrials.cost import (
    analyze_roi,
    apply_cost_overrides,
    parse_cost_file,
    summarize_costs,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import RunStatus
from tests.test_report import sample_result


def _suite(history: RunRepository) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-cost",
            suite_name="Cost",
            suite_path="suite.yaml",
            repo_root="/repo",
            base_commit="abc",
            started_at="start",
            finished_at="finish",
            status="passed",
            total_runs=4,
            passed_runs=3,
            failed_runs=1,
            blocked_runs=0,
            error_runs=0,
            average_score=80,
            artifact_directory="/repo/.codetrials/runs/suite-cost",
            report_json_path=None,
            report_html_path=None,
        )
    )


def _insert(
    history: RunRepository,
    agent: str,
    attempt: int,
    status: RunStatus,
    cost: float | None,
    tags: tuple[str, ...],
) -> None:
    base = sample_result()
    result = replace(
        base,
        run_id=f"run-{agent}-{attempt}",
        suite_run_id="suite-cost",
        agent_name=agent,
        task_id="fix",
        attempt=attempt,
        status=status,
        estimated_cost_usd=cost,
        cost_available=cost is not None,
        task_tags=tags,
    )
    history.insert_agent_run("suite-cost", result)


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    _suite(history)
    _insert(history, "fast", 1, "passed", 0.01, ("bugfix",))
    _insert(history, "fast", 2, "failed", 0.01, ("bugfix",))
    _insert(history, "slow", 1, "passed", 0.10, ("bugfix",))
    _insert(history, "slow", 2, "passed", None, ("bugfix",))
    return history


def test_summarize_costs_buckets(tmp_path: Path) -> None:
    report = summarize_costs(_history(tmp_path), "suite-cost")
    assert report.total_runs == 4
    assert report.runs_with_cost == 3
    assert round(report.total_cost_usd, 4) == 0.12
    by_agent = {bucket.key: bucket for bucket in report.by_agent}
    assert round(by_agent["fast"].total_cost_usd, 4) == 0.02
    assert by_agent["slow"].runs_with_cost == 1


def test_roi_cost_per_pass(tmp_path: Path) -> None:
    roi = analyze_roi(summarize_costs(_history(tmp_path), "suite-cost"))
    by_agent = {entry.key: entry for entry in roi.by_agent}
    # fast: $0.02 over 1 pass -> $0.02/pass; slow: missing price for the second pass.
    assert by_agent["fast"].cost_per_pass_usd == 0.02
    assert by_agent["slow"].cost_per_pass_usd is None
    assert roi.best_value_agent == "fast"


def test_import_json_costs(tmp_path: Path) -> None:
    history = _history(tmp_path)
    costs = tmp_path / "costs.json"
    costs.write_text(json.dumps({"run-slow-2": 0.20, "run-missing": 0.99}), encoding="utf-8")
    overrides = parse_cost_file(costs)
    result = apply_cost_overrides(history, overrides)
    assert result.applied == 1
    assert result.missing == ("run-missing",)
    updated = summarize_costs(history, "suite-cost")
    assert updated.runs_with_cost == 4


def test_import_csv_costs(tmp_path: Path) -> None:
    history = _history(tmp_path)
    costs = tmp_path / "costs.csv"
    costs.write_text("run_id,cost_usd\nrun-fast-1,0.05\n", encoding="utf-8")
    overrides = parse_cost_file(costs)
    assert overrides[0].cost_usd == 0.05
    result = apply_cost_overrides(history, overrides)
    assert result.applied == 1


def test_zero_is_a_price_but_invalid_numbers_are_not(tmp_path: Path) -> None:
    path = tmp_path / "cost.json"
    path.write_text(
        json.dumps(
            [
                {"run_id": "a", "cost_usd": 0},
                {"run_id": "b", "cost_usd": "nan"},
                {"run_id": "c", "cost_usd": -1},
            ]
        )
    )
    assert [r.cost_usd for r in parse_cost_file(path)] == [0]
