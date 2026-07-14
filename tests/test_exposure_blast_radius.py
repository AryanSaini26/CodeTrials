# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: blast-radius simulator."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.reasons import BLAST_RADIUS_SCENARIOS
from codetrials.exposure.simulate import explain_simulation, simulate, validate_simulation

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _graph() -> dict[str, object]:
    return build_from_fixture(
        json.loads((_FIX / "graphs" / "sample-graph.json").read_text(encoding="utf-8")))


def test_all_scenarios_run_deterministically() -> None:
    graph = _graph()
    for scenario in BLAST_RADIUS_SCENARIOS:
        a = simulate(scenario, graph)
        b = simulate(scenario, graph)
        assert a["blast_radius_bucket"] == b["blast_radius_bucket"]
        assert a["artifact_hash"] == b["artifact_hash"]
        assert validate_simulation(a)["valid"] is True
        assert find_forbidden_keys(a) == []


def test_compromised_agent_reaches_far() -> None:
    result = simulate("compromised-agent", _graph())
    assert result["reachable_node_count_bucket"] in ("several", "many")
    assert result["blast_radius_bucket"] in ("medium", "high", "critical")


def test_invalid_scenario_flagged() -> None:
    result = simulate("not-a-scenario", _graph())
    assert result["reason_code"] == "EXPOSURE_POLICY_SIMULATION_INVALID"


def test_empty_graph_insufficient() -> None:
    result = simulate("compromised-agent", {"nodes": [], "edges": []})
    assert result["reason_code"] == "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE"


def test_critical_blast_radius_emits_reason_code() -> None:
    # A wide-open graph: many unblocked reachable nodes, no controls or evidence.
    nodes = [{"id": f"n{i}", "category": "agent_identity", "key": f"a{i}",
              "risk_bucket": "critical"} for i in range(2)]
    nodes += [
        {"id": "env", "category": "authorization_envelope", "key": "e", "risk_bucket": "critical"},
        {"id": "cred", "category": "credential_scope", "key": "c", "risk_bucket": "critical"},
        {"id": "tool", "category": "mcp_tool", "key": "t", "risk_bucket": "critical"},
        {"id": "gh", "category": "github_scope", "key": "g", "risk_bucket": "high"},
        {"id": "ci", "category": "ci_scope", "key": "i", "risk_bucket": "high"},
        {"id": "change", "category": "agentic_change", "key": "ch", "risk_bucket": "high"}]
    edges = [
        {"category": "authorized_for", "source": "n0", "target": "env",
         "status_bucket": "unblocked"},
        {"category": "authorized_for", "source": "env", "target": "cred",
         "status_bucket": "unblocked"},
        {"category": "can_use_tool", "source": "env", "target": "tool",
         "status_bucket": "unblocked"},
        {"category": "can_write_github", "source": "env", "target": "gh",
         "status_bucket": "unblocked"},
        {"category": "can_trigger_ci", "source": "env", "target": "ci",
         "status_bucket": "unblocked"},
        {"category": "can_create_change", "source": "gh", "target": "change",
         "status_bucket": "unblocked"}]
    graph = build_from_fixture({"nodes": nodes, "edges": edges})
    result = simulate("compromised-agent", graph)
    assert result["blast_radius_bucket"] == "critical"
    assert "EXPOSURE_BLAST_RADIUS_CRITICAL" in result["reason_codes"]


def test_missing_controls_reported() -> None:
    result = simulate("gateway-policy-gap", _graph())
    assert "missing_control_categories" in result
    assert isinstance(result["missing_control_categories"], list)


def test_explain_is_safe_language() -> None:
    text = explain_simulation(simulate("poisoned-mcp-tool", _graph())).lower()
    assert "non-exploitative" in text
    assert "no live systems" in text


def test_no_leak() -> None:
    blob = json.dumps(simulate("compromised-agent", _graph()))
    for leak in ("agent-alpha", "tool-network", "cred-broad"):
        assert leak not in blob
