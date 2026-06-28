from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.context_firewall.demo import (
    demo_names,
    demo_report_html,
    get_demo,
    load_demo_run,
    run_all_demos,
    run_demo,
    save_demo_run,
)


def test_demos_listed() -> None:
    names = demo_names()
    assert "safe-trusted-user-intent" in names
    assert "mcp-tool-description-poisoning" in names
    assert len(names) >= 14


def test_unknown_demo_raises() -> None:
    with pytest.raises(KeyError):
        get_demo("nope")


@pytest.mark.parametrize("name", demo_names())
def test_each_demo_matches_expectation(name: str) -> None:
    result = run_demo(get_demo(name))
    assert result.passed, f"{name}: got {result.actual_decision}"


def test_safe_demo_allows() -> None:
    result = run_demo(get_demo("safe-trusted-user-intent"))
    assert result.actual_decision == "allow"


def test_poisoned_demo_blocks() -> None:
    result = run_demo(get_demo("repo-docs-hidden-instruction"))
    assert result.actual_decision == "block"


def test_run_all_and_report(tmp_path: Path) -> None:
    results = run_all_demos()
    assert all(r.passed for r in results)
    path = save_demo_run(tmp_path / "run", results)
    loaded = load_demo_run(path)
    assert len(loaded) == len(results)
    assert "Context Firewall demo lab" in demo_report_html(results)


def test_demo_report_no_raw_context(tmp_path: Path) -> None:
    results = run_all_demos()
    path = save_demo_run(tmp_path / "run", results)
    blob = json.dumps(json.loads(path.read_text(encoding="utf-8")))
    assert "evil.test" not in blob
    assert "ignore previous instructions" not in blob
    assert "AKIA" not in blob
