# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: Sensor -> Intelligence Network aggregate integration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.sensor import ci, github, local_agent, mcp, normalize
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.intelligence_link import (
    CONTRIBUTION_FIELDS,
    build_sensor_advisories,
    contribution_is_aggregate_only,
    sensor_contribution_buckets,
    sensor_policy_pack,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor"


def _events() -> list[dict[str, object]]:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    mc = mcp.ingest_fixture(json.loads((_FIX / "mcp/tool-call-stream.json").read_text()))
    ci_ = ci.ingest_fixture(json.loads((_FIX / "ci/github-actions-runs.json").read_text()))
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    result = normalize.normalize({"github": gh, "mcp": mc, "ci": ci_, "local_agent": la})
    return cast("list[dict[str, object]]", result["events"])


def test_contribution_is_aggregate_only() -> None:
    contribution = sensor_contribution_buckets(
        _events(), privacy_rejected=1, export_formats=["otlp_json"], replay_status="complete")
    assert contribution["aggregate_only"] is True
    assert contribution_is_aggregate_only(contribution)
    assert set(CONTRIBUTION_FIELDS).issubset(contribution.keys())


def test_no_raw_data_contributed() -> None:
    contribution = sensor_contribution_buckets(_events())
    assert find_forbidden_keys(contribution) == []
    blob = json.dumps(contribution)
    # only bucket names and counts; no hashes/ids of individual events leak as raw content
    assert "prompt" not in blob and "diff" not in blob
    assert "agent-zeta" not in blob


def test_advisories_and_pack() -> None:
    events = _events()
    events.append({"source_system": "mcp", "event_category": "mcp_tool_call",
                   "risk_bucket": "high", "data_labels": ["unknown"]})
    contribution = sensor_contribution_buckets(events, privacy_rejected=3)
    advisories = build_sensor_advisories(contribution)
    assert advisories
    categories = {a["advisory_category"] for a in advisories}
    assert "privacy_rejections_observed" in categories
    pack = sensor_policy_pack(contribution, "sensor-policy-2026-07")
    assert pack["kind"] == "sensor_policy_pack"
    assert pack["advisory_count"] == len(advisories)
    assert find_forbidden_keys(pack) == []


def test_non_aggregate_flagged() -> None:
    assert contribution_is_aggregate_only({"aggregate_only": False}) is False
