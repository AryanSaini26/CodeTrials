# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 9: WorkGraph simulation."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.simulate import (
    simulate_workgraph,
    simulation_from_dict,
    simulation_report_html,
)
from tests.workgraph_fixtures import compiled


def test_simulation_buckets_and_approvals() -> None:
    _, graph = compiled("payment")
    sim = simulate_workgraph(graph)
    assert sim.estimated_risk_bucket in {"low", "medium", "high", "critical"}
    assert "human_review" in sim.required_approvals
    assert find_forbidden_keys(sim.to_dict()) == []


def test_low_vs_high_risk() -> None:
    _, docs = compiled("docs")
    _, payment = compiled("payment")
    order = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    assert order[simulate_workgraph(payment).estimated_risk_bucket] >= \
        order[simulate_workgraph(docs).estimated_risk_bucket]


def test_roundtrip_and_report() -> None:
    _, graph = compiled("feature")
    sim = simulate_workgraph(graph)
    assert simulation_from_dict(sim.to_dict()).simulation_id == sim.simulation_id
    assert "<table" in simulation_report_html(sim)
