# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: telemetry exporters (otlp/jsonl/splunk/elastic/sigma/markdown)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from typing import cast

from codetrials.sensor import ci, github, local_agent, mcp, normalize
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.export import SensorExportError, export_events, validate_export

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor"


def _events() -> list[dict[str, object]]:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    mc = mcp.ingest_fixture(json.loads((_FIX / "mcp/tool-call-stream.json").read_text()))
    ci_ = ci.ingest_fixture(json.loads((_FIX / "ci/github-actions-runs.json").read_text()))
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    result = normalize.normalize({"github": gh, "mcp": mc, "ci": ci_, "local_agent": la})
    return cast("list[dict[str, object]]", result["events"])


@pytest.mark.parametrize(
    "fmt", ["otlp-json", "jsonl", "splunk-hec", "elastic", "sigma", "markdown"])
def test_every_format_generates_and_validates(fmt: str) -> None:
    text, meta = export_events(_events(), fmt)
    assert validate_export(text, fmt)
    assert meta["state"] == "sensor_export_ready"
    assert meta["event_count"] == 10
    assert find_forbidden_keys(json.loads(text) if fmt in (
        "otlp-json", "splunk-hec") else text) == []


def test_unknown_format_raises() -> None:
    with pytest.raises(SensorExportError):
        export_events(_events(), "protobuf")


def test_privacy_rejection_blocks_export() -> None:
    with pytest.raises(SensorExportError):
        export_events([{"source_system": "mcp", "prompt": "leak me"}], "jsonl")


def test_otlp_has_spans() -> None:
    text, _ = export_events(_events(), "otlp-json")
    data = json.loads(text)
    spans = data["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len(spans) == 10
    assert all("attributes" in span for span in spans)


def test_sigma_targets_high_risk() -> None:
    text, _ = export_events(_events(), "sigma")
    assert "risk_bucket" in text
    assert "condition: selection" in text
