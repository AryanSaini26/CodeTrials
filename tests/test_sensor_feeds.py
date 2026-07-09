# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: downstream feed adapters."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.sensor import ci, github, local_agent, mcp, normalize
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.feeds import (
    build_feed,
    explain,
    feed_adr,
    feed_gateway,
    feed_redteam,
    feed_trust,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor"


def _events() -> list[dict[str, object]]:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    mc = mcp.ingest_fixture(json.loads((_FIX / "mcp/tool-call-stream.json").read_text()))
    ci_ = ci.ingest_fixture(json.loads((_FIX / "ci/github-actions-runs.json").read_text()))
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    result = normalize.normalize({"github": gh, "mcp": mc, "ci": ci_, "local_agent": la})
    return cast("list[dict[str, object]]", result["events"])


def test_all_feeds_generate_source_free() -> None:
    events = _events()
    for feed in (feed_gateway(events), feed_adr(events), feed_trust(events),
                 feed_redteam(events)):
        assert feed["state"] == "sensor_feed_ready"
        assert feed["reason_code"] == "SENSOR_FEED_READY"
        assert feed["entry_count"] > 0
        assert find_forbidden_keys(feed) == []


def test_clean_feed_disposition() -> None:
    clean = [{"event_id": "e", "event_category": "github_check_event", "risk_bucket": "low",
              "trace_id": "t", "artifact_hash": "h"}]
    feed = build_feed(clean, "trust")
    assert feed["disposition"] == "clean"


def test_critical_feed_disposition() -> None:
    critical = [{"event_id": "e", "event_category": "mcp_tool_call", "risk_bucket": "critical",
                 "trace_id": "t", "artifact_hash": "h"}]
    feed = build_feed(critical, "gateway")
    assert feed["disposition"] == "critical"
    assert feed["worst_risk_bucket"] == "critical"


def test_unknown_feed_disposition() -> None:
    feed = build_feed([{"event_id": "e", "event_category": "unknown", "risk_bucket": "low"}],
                      "gateway")
    assert feed["disposition"] == "unknown"
    assert feed["entry_count"] == 0


def test_unknown_target() -> None:
    feed = build_feed(_events(), "mars")
    assert feed["state"] == "sensor_replay_failed"
    assert "reuses the downstream" in explain(feed_gateway(_events()))
