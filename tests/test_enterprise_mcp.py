# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: MCP integration adapter."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.mcp import (
    build_report,
    discover,
    inventory_is_safe,
    policy_template,
    proxy_config,
)

_FIXTURE = (Path(__file__).resolve().parents[1]
            / "fixtures/enterprise/mcp/servers.json")


def _inventory() -> dict[str, object]:
    return discover(json.loads(_FIXTURE.read_text(encoding="utf-8")))


def test_discover_counts_servers_and_tools() -> None:
    inv = _inventory()
    assert inv["server_count"] == 5
    assert inv["tool_count"] == 5


def test_unsigned_and_unauthenticated_flagged() -> None:
    inv = _inventory()
    flags = inv["flag_summary"]
    assert flags.get("unsigned", 0) >= 1
    assert flags.get("unauthenticated", 0) >= 1
    assert flags.get("unknown_provenance", 0) >= 1


def test_safe_signed_tool_has_no_flags() -> None:
    inv = _inventory()
    github = next(t for t in inv["tools"] if t["tool_category"] == "github")
    assert github["flags"] == []
    assert github["signature_status"] == "valid"


def test_risk_buckets_assigned() -> None:
    inv = _inventory()
    risk = inv["risk_summary"]
    assert sum(risk.values()) == inv["tool_count"]
    assert "critical" in risk or "high" in risk


def test_proxy_config_is_fixture_and_blocks_egress() -> None:
    config = proxy_config()
    assert config["mode"] == "fixture"
    assert config["network_egress"] == "blocked_by_default"
    assert config["secret_to_network"] == "blocked"


def test_policy_template_is_yaml_text() -> None:
    text = policy_template()
    assert "gateway_dataflow_blocked" in text
    assert "gateway_signature_invalid" in text


def test_report_and_inventory_are_privacy_safe() -> None:
    inv = _inventory()
    assert inventory_is_safe(inv)
    assert find_forbidden_keys(inv) == []
    report = build_report(inv)
    assert "<table" in report
    assert "unsigned-net-mcp" not in report
