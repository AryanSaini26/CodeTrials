# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: replay lab."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.sensor import ci, github, local_agent, mcp, normalize
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.replay import explain, replay

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor"


def _events() -> list[dict[str, object]]:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    mc = mcp.ingest_fixture(json.loads((_FIX / "mcp/tool-call-stream.json").read_text()))
    ci_ = ci.ingest_fixture(json.loads((_FIX / "ci/github-actions-runs.json").read_text()))
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    result = normalize.normalize({"github": gh, "mcp": mc, "ci": ci_, "local_agent": la})
    return cast("list[dict[str, object]]", result["events"])


def test_full_replay_routes_all_targets() -> None:
    result = replay(_events())
    assert result["replay_status"] == "complete"
    assert set(result["routed"]) == {"gateway", "adr", "trust", "redteam"}
    assert result["skipped"] == 0
    assert find_forbidden_keys(result) == []


def test_target_specific_replay() -> None:
    for target in ("gateway", "adr", "trust"):
        result = replay(_events(), target=target)
        assert set(result["routed"]) == {target}
        assert result["target"] == target


def test_unsupported_events_recorded() -> None:
    events = [{"event_id": "e1", "event_category": "unknown", "risk_bucket": "low"}]
    result = replay(events)
    assert result["skipped"] == 1
    assert result["replay_status"] == "failed"


def test_partial_replay() -> None:
    events = [*_events(), {"event_id": "u", "event_category": "unknown", "risk_bucket": "low"}]
    result = replay(events)
    assert result["replay_status"] == "partial"
    assert result["skipped"] == 1


def test_replay_is_deterministic() -> None:
    assert replay(_events())["replay_hash"] == replay(_events())["replay_hash"]


def test_malformed_target_fails() -> None:
    result = replay(_events(), target="mars")
    assert result["replay_status"] == "failed"
    assert "read-only" in explain(replay(_events())).lower()
