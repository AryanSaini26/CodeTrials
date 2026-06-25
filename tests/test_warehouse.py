from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from codetrials.warehouse import WarehouseError, WarehouseStore, rows_to_jsonl
from tests.test_report import sample_result


def _suite(history: RunRepository, suite_id: str = "suite-w") -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id=suite_id, suite_name="Bench", suite_path="suite.yaml", repo_root="/repo",
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory="/repo/runs", report_json_path=None,
            report_html_path=None,
        )
    )


def _insert(
    history: RunRepository, agent: str, attempt: int, status: RunStatus, score: float,
    tags: tuple[str, ...], findings: tuple[Finding, ...] = (), suite_id: str = "suite-w",
) -> None:
    base = sample_result()
    history.insert_agent_run(
        suite_id,
        replace(
            base, run_id=f"{agent}-{attempt}", suite_run_id=suite_id, agent_name=agent,
            task_id="t", attempt=attempt, status=status,
            score=replace(base.score, final_score=score, risk_penalty=0), task_tags=tags,
            findings=findings,
        ),
    )


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    _suite(history)
    for attempt in range(1, 4):
        _insert(history, "claude", attempt, "passed", 95, ("docs",))
    finding = (Finding("secret_detected", "critical", "x", blocking=True),)
    _insert(history, "risky", 1, "blocked", 70, ("auth",), findings=finding)
    _insert(history, "risky", 2, "passed", 80, ("auth",))
    return history


def test_ingest_and_stats(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    count = store.ingest_all(_history(tmp_path))
    assert count == 5
    stats = store.stats()
    assert stats["benchmark_results"] == 5
    assert stats["benchmark_trust_scores"] >= 2


def test_ingest_latest_requires_history(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    RunRepository(tmp_path)  # empty
    with pytest.raises(WarehouseError):
        store.ingest_latest(RunRepository(tmp_path))


def test_aggregate_scores(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    store.ingest_all(_history(tmp_path))
    rows = {(r.agent, r.task_type): r for r in store.aggregate_rows()}
    claude = rows[("claude", "docs")]
    assert claude.sample_size == 3
    assert claude.security_score == 1.0
    risky = rows[("risky", "auth")]
    assert risky.policy_violation_rate == 0.5  # 1 of 2 blocked


def test_public_export_has_no_identifiers(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    store.ingest_all(_history(tmp_path))
    rows = store.export_rows("public-aggregate")
    text = rows_to_jsonl(rows)
    assert "suite-w" not in text  # no run identifiers
    assert "/repo" not in text
    assert "agent" in text  # aggregate agent name is allowed


def test_raw_export_has_results(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    store.ingest_all(_history(tmp_path))
    rows = store.export_rows("raw-local")
    assert any(r.get("run_id") == "suite-w" for r in rows)


def test_unknown_level_raises(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    store.ingest_all(_history(tmp_path))
    with pytest.raises(WarehouseError):
        store.export_rows("nope")


def test_jsonl_roundtrip(tmp_path: Path) -> None:
    store = WarehouseStore(tmp_path)
    store.ingest_all(_history(tmp_path))
    text = rows_to_jsonl(store.export_rows("anonymous-aggregate"))
    for line in text.strip().splitlines():
        json.loads(line)
