# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: counterfactual policy simulator."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.policy_sim import (
    default_template,
    explain_policy_result,
    parse_policy,
    run_policy_simulation,
    validate_policy,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _open_graph() -> dict[str, object]:
    # An unblocked agent->tool->github->change graph with no controls.
    return build_from_fixture({
        "nodes": [
            {"id": "a", "category": "agent_identity", "key": "a", "risk_bucket": "high"},
            {"id": "e", "category": "authorization_envelope", "key": "e", "risk_bucket": "high"},
            {"id": "t", "category": "mcp_tool", "key": "t", "risk_bucket": "high"},
            {"id": "s", "category": "mcp_server", "key": "s", "risk_bucket": "high"},
            {"id": "gh", "category": "github_scope", "key": "g", "risk_bucket": "high"},
            {"id": "ch", "category": "agentic_change", "key": "c", "risk_bucket": "high"}],
        "edges": [
            {"category": "authorized_for", "source": "a", "target": "e",
             "status_bucket": "unblocked"},
            {"category": "can_use_tool", "source": "e", "target": "t",
             "status_bucket": "unblocked"},
            {"category": "can_access_mcp", "source": "t", "target": "s",
             "status_bucket": "unblocked"},
            {"category": "can_write_github", "source": "e", "target": "gh",
             "status_bucket": "unblocked"},
            {"category": "can_create_change", "source": "gh", "target": "ch",
             "status_bucket": "unblocked"}]})


def test_default_template_valid() -> None:
    ok, errors = validate_policy(default_template())
    assert ok, errors


def test_invalid_policy_rejected() -> None:
    ok, errors = validate_policy('version: "1.0"\npolicy_changes:\n  - not_a_change\n')
    assert ok is False
    assert any("unknown policy_change" in e for e in errors)

    ok2, _errors2 = validate_policy('version: "1.0"\npolicy_changes: []\n')
    assert ok2 is False


def test_policy_improves_blast_radius() -> None:
    policy = parse_policy(default_template())
    result = run_policy_simulation(policy, _open_graph())
    assert result["reason_code"] == "EXPOSURE_POLICY_SIMULATION_READY"
    assert result["direction"] in ("improved", "unchanged")
    # Gating MCP tools + blocking unauthed tools should not worsen it.
    assert result["direction"] != "worsened"
    assert find_forbidden_keys(result) == []


def test_fixture_policy_runs() -> None:
    policy_text = (_FIX / "policies" / "reduce-mcp-network-scope.yaml").read_text(encoding="utf-8")
    ok, _errors = validate_policy(policy_text)
    assert ok
    result = run_policy_simulation(parse_policy(policy_text), _open_graph())
    assert "before_blast_radius_bucket" in result
    assert "after_blast_radius_bucket" in result


def test_empty_policy_invalid() -> None:
    result = run_policy_simulation({"scenario": "compromised-agent", "policy_changes": []},
                                   _open_graph())
    assert result["reason_code"] == "EXPOSURE_POLICY_SIMULATION_INVALID"


def test_explain_says_counterfactual() -> None:
    policy = parse_policy(default_template())
    text = explain_policy_result(run_policy_simulation(policy, _open_graph())).lower()
    assert "counterfactual only" in text
    assert "no live policy" in text


def test_no_leak() -> None:
    policy = parse_policy(default_template())
    blob = json.dumps(run_policy_simulation(policy, _open_graph()))
    assert "acme" not in blob
