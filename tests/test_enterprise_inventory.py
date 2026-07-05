# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 12: enterprise inventory builder."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.ci import ingest_runs
from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.github_agents import detect_agents
from codetrials.enterprise.github_events import ingest_events, normalize_ingested
from codetrials.enterprise.inventory import (
    build_inventory,
    build_report,
    explain_inventory,
    inventory_is_safe,
)
from codetrials.enterprise.mcp import discover
from codetrials.enterprise.secrets_provider import fixture_provider

_FIX = Path(__file__).resolve().parents[1] / "fixtures/enterprise"


def _full_inputs() -> dict[str, object]:
    gh = json.loads((_FIX / "github/org-events.json").read_text(encoding="utf-8"))
    ingested = ingest_events(gh)
    return {
        "github-agent-activity.json": detect_agents(normalize_ingested(ingested)),
        "github-events.json": ingested,
        "mcp-inventory.json": discover(
            json.loads((_FIX / "mcp/servers.json").read_text(encoding="utf-8"))),
        "ci-events.json": ingest_runs(
            json.loads((_FIX / "ci/github-actions-runs.json").read_text(encoding="utf-8"))),
        "secrets-provider.json": fixture_provider(),
        "enterprise-policy.yaml": "profile: github-mcp-ci\n",
    }


def test_complete_inventory() -> None:
    inv = build_inventory(_full_inputs())
    assert inv["coverage"] == "complete"
    assets = inv["assets"]
    assert assets["mcp_servers"] == 5
    assert assets["tools"] == 5
    assert assets["repos"] >= 1
    assert assets["ci_workflows"] == 5
    assert assets["secret_scopes"] >= 1
    assert inv["policy_present"] is True


def test_partial_inventory() -> None:
    inputs = _full_inputs()
    del inputs["mcp-inventory.json"]
    del inputs["ci-events.json"]
    inv = build_inventory(inputs)
    assert inv["coverage"] == "partial"
    assert inv["assets"]["tools"] == 0


def test_empty_inventory() -> None:
    inv = build_inventory({})
    assert inv["coverage"] == "empty"
    assert inv["risk_bucket"] == "low"


def test_unknown_assets_counted() -> None:
    inv = build_inventory(_full_inputs())
    assert inv["unknown_assets"]["tools"] >= 1  # mystery-tool
    assert inv["risk_bucket"] in {"high", "critical"}


def test_explain_and_report_privacy_safe() -> None:
    inv = build_inventory(_full_inputs())
    assert inventory_is_safe(inv)
    assert find_forbidden_keys(inv) == []
    assert "risk" in explain_inventory(inv).lower()
    report = build_report(inv)
    assert "<table" in report
    assert "example-org" not in report
