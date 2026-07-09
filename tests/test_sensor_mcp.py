# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: MCP tool-call sensor ingestion and auth-posture checks."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.mcp import (
    auth_check,
    ingest_fixture,
    normalize_event,
    privacy_check,
    render_report,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor" / "mcp"


def _load(name: str) -> object:
    return json.loads((_FIX / name).read_text(encoding="utf-8"))


def test_fixtures_exist() -> None:
    for name in ("tool-call-stream.json", "server-auth-metadata.json", "secret-tool-input.json"):
        assert (_FIX / name).is_file()


def test_ingest_and_source_free() -> None:
    result = ingest_fixture(_load("tool-call-stream.json"))
    assert result["event_count"] == 3
    assert result["state"] == "sensor_event_ingested"
    assert find_forbidden_keys(result) == []
    blob = json.dumps(result)
    assert "agent-zeta" not in blob and "call-zeta" not in blob


def test_network_and_secrets_risk() -> None:
    network = normalize_event({"call_id": "x", "tool": "http_fetch", "server_category": "remote"})
    assert network["tool_category"] == "network"
    assert network["risk_bucket"] == "medium"
    secrets = normalize_event({"call_id": "y", "tool": "vault_read"})
    assert secrets["tool_category"] == "secrets"
    assert secrets["risk_bucket"] == "high"


def test_auth_check_posture() -> None:
    result = auth_check(_load("server-auth-metadata.json"))
    assert result["server_count"] == 2
    assert result["risk_bucket"] == "high"
    clean, risky = result["servers"]
    assert "mcp_auth_present" in clean["checks"]
    assert "mcp_auth_missing" in risky["checks"]
    assert "mcp_scope_too_broad" in risky["checks"]
    assert find_forbidden_keys(result) == []


def test_missing_server_metadata_is_unattested() -> None:
    result = auth_check("garbage")
    assert result["servers"][0]["checks"] == ["mcp_server_unattested"]
    assert result["servers"][0]["risk_bucket"] == "high"


def test_privacy_rejects_raw_tool_response() -> None:
    result = privacy_check(_load("secret-tool-input.json"))
    assert result["rejected_count"] == 1
    assert result["rejected"][0]["reason_code"] == "SENSOR_EVENT_REJECTED_PRIVACY"


def test_malformed_event_is_unknown() -> None:
    result = ingest_fixture(42)
    assert result["events"][0]["event_category"] == "unknown"


def test_report_source_free() -> None:
    ingest = ingest_fixture(_load("tool-call-stream.json"))
    auth = auth_check(_load("server-auth-metadata.json"))
    html = render_report(ingest, auth)
    assert "Source-free" in html
    assert "No raw tool" in html
