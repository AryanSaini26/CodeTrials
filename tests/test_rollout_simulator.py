# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 15: rollout simulator for expansion/restriction/policy and low evidence."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.simulator import (
    explain_simulation,
    simulate_rollout,
    simulation_from_dict,
    simulation_report_html,
)
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_expansion_restriction_and_policy() -> None:
    evidence = org_evidence()
    expand = simulate_rollout(evidence, action="expand_agent", agent="claude-code")
    assert expand.action == "expand_agent"
    restrict = simulate_rollout(evidence, action="restrict_agent", agent="codex")
    assert restrict.action == "restrict_agent"
    policy = simulate_rollout(evidence, action="apply_policy")
    assert policy.required_guardrails


def test_low_evidence_lowers_confidence() -> None:
    sim = simulate_rollout(scenario_evidence("needs-more-evidence"), action="expand_agent",
                           agent="cursor")
    assert sim.confidence == "low"


def test_public_safe_and_roundtrip() -> None:
    sim = simulate_rollout(org_evidence(), action="expand_agent", agent="claude-code",
                           team="backend")
    assert find_forbidden_keys(sim.to_dict()) == []
    assert simulation_from_dict(sim.to_dict()).simulation_id == sim.simulation_id
    assert sim.simulation_id in explain_simulation(sim)
    assert "<table" in simulation_report_html(sim)
