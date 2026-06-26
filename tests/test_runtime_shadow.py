from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.runtime.shadow import (
    ShadowStore,
    compare_shadow,
    shadow_report_markdown,
    shadow_signals_json,
    shadow_trust_signals,
)


def test_run_is_isolated_and_non_production(tmp_path: Path) -> None:
    store = ShadowStore(tmp_path)
    run = store.create_run("ISSUE-1", ("claude-code", "codex", "cursor"))
    assert run.production is False
    assert run.status == "completed"
    assert len(run.outcomes) == 3
    # Nothing was written to the repo other than the shadow DB.
    assert {p.name for p in tmp_path.iterdir()} == {".codetrials"}


def test_run_is_deterministic(tmp_path: Path) -> None:
    a = ShadowStore(tmp_path / "a").create_run("ISSUE-1", ("claude-code",))
    b = ShadowStore(tmp_path / "b").create_run("ISSUE-1", ("claude-code",))
    assert a.outcomes[0].score == b.outcomes[0].score
    assert a.outcomes[0].files_changed == b.outcomes[0].files_changed


def test_empty_agents_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ShadowStore(tmp_path).create_run("ISSUE-1", ())


def test_compare_ranks_and_finds_better(tmp_path: Path) -> None:
    run = ShadowStore(tmp_path).create_run("ISSUE-9", ("a", "b", "c"))
    comparison = compare_shadow(run, baseline_agent="a")
    scores = [o.score for o in comparison.ranked]
    assert scores == sorted(scores, reverse=True)
    assert comparison.best_agent == comparison.ranked[0].agent
    for agent in comparison.better_than_baseline:
        assert agent != "a"


def test_report_marks_non_production(tmp_path: Path) -> None:
    run = ShadowStore(tmp_path).create_run("ISSUE-2", ("a", "b"))
    report = shadow_report_markdown(compare_shadow(run))
    assert "Non-production" in report
    assert "ISSUE-2" in report


def test_trust_signals_are_advisory(tmp_path: Path) -> None:
    run = ShadowStore(tmp_path).create_run("ISSUE-3", ("a", "b"))
    signals = shadow_trust_signals(run)
    assert signals["production"] is False
    assert signals["source"] == "shadow"
    parsed = json.loads(shadow_signals_json(run))
    assert set(parsed["agents"]) == {"a", "b"}


def test_latest_run(tmp_path: Path) -> None:
    store = ShadowStore(tmp_path)
    store.create_run("ISSUE-1", ("a",))
    second = store.create_run("ISSUE-2", ("b",))
    latest = store.latest_run()
    assert latest is not None
    assert latest.id == second.id
