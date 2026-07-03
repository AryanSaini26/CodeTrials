# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for AgentOps fallback, switching, and handoff (Phase 15)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.fallback import (
    build_fallback_plan,
    explain_fallback,
    fallback_from_dict,
    switch_agent,
)
from codetrials.agentops.handoff import build_handoff, handoff_report_md

_ROUTING = {"preferred_agent": "cursor", "fallback_agent": "codex"}
_ROUTING_NO_FALLBACK = {"preferred_agent": "cursor", "fallback_agent": ""}


def _monitor(decision: str, signals=(), reasons=()) -> dict[str, object]:
    return {"session_id": "s", "decision": decision, "signals": list(signals),
            "reason_codes": list(reasons), "confidence": "medium"}


def test_switch_when_fallback_available() -> None:
    plan = build_fallback_plan(_ROUTING, _monitor("monitor_pause"))
    assert plan.strategy == "switch_to_fallback"
    assert plan.fallback_available is True


def test_human_handoff_when_no_fallback() -> None:
    plan = build_fallback_plan(_ROUTING_NO_FALLBACK, _monitor("monitor_pause"))
    assert plan.strategy == "human_handoff"
    assert plan.fallback_available is False


def test_human_handoff_when_block() -> None:
    plan = build_fallback_plan(_ROUTING, _monitor("monitor_block"))
    assert plan.strategy == "human_handoff"


def test_continue_when_monitor_continue() -> None:
    plan = build_fallback_plan(_ROUTING, _monitor("monitor_continue"))
    assert plan.strategy == "continue"
    assert plan.requires_confirmation is False


def test_switch_dry_run_and_confirm() -> None:
    plan = build_fallback_plan(_ROUTING, _monitor("monitor_switch_agent"))
    dry = switch_agent(plan, confirm=False)
    assert dry.executed is False
    assert "--confirm" in dry.note
    live = switch_agent(plan, confirm=True)
    assert live.executed is True
    assert live.to_agent == "codex"


def test_switch_no_fallback_recommends_human() -> None:
    plan = build_fallback_plan(_ROUTING_NO_FALLBACK, _monitor("monitor_pause"))
    result = switch_agent(plan, confirm=True)
    assert result.executed is False
    assert "human handoff" in result.note


def test_fallback_roundtrip_and_public_safe() -> None:
    plan = build_fallback_plan(
        _ROUTING, _monitor("monitor_pause", reasons=("EARLY_WARNING_CI_TOUCH",)))
    restored = fallback_from_dict(plan.to_dict())
    assert restored.strategy == plan.strategy
    assert "Fallback" in explain_fallback(plan)
    blob = json.dumps(plan.to_dict())
    for forbidden in ("/Users/", "prompt", "diff"):
        assert forbidden not in blob


def test_handoff_package_layout(tmp_path: Path) -> None:
    result = build_handoff(
        tmp_path / "handoff",
        task={"task_category": "bugfix"},
        routing=_ROUTING,
        trace_summary={"session_id": "s", "event_count": 12},
        monitor=_monitor("monitor_pause", signals=("ci_file_touched",),
                         reasons=("EARLY_WARNING_CI_TOUCH",)),
        intervention={"action": "pause"},
    )
    expected = {"README.md", "task-summary.json", "routing-decision.json", "trace-summary.json",
                "monitor-result.json", "intervention.json", "risky-signals.json",
                "suggested-next-steps.md", "evidence-hashes.json"}
    assert expected.issubset(set(result.files))
    for name in result.files:
        assert (result.directory / name).is_file()


def test_handoff_public_safe(tmp_path: Path) -> None:
    build_handoff(
        tmp_path / "h",
        task={"task_category": "auth_change", "raw_private_ref": "abc123"},
        routing=_ROUTING,
        trace_summary={"session_id": "s"},
        monitor=_monitor("monitor_block"),
        intervention={"action": "block"},
    )
    combined = "\n".join(
        (tmp_path / "h" / name).read_text(encoding="utf-8")
        for name in ("README.md", "suggested-next-steps.md")
    )
    # Concrete private values must never leak (the README disclaimer names excluded categories).
    for forbidden in ("/Users/", "orders.py", "abc123", "src/auth"):
        assert forbidden not in combined


def test_handoff_report_md() -> None:
    report = handoff_report_md({"task_category": "bugfix"}, _monitor("monitor_pause"),
                               {"action": "pause"})
    assert "handoff report" in report
    assert "bugfix" in report
