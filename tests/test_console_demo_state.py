# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: console demo state generator."""

from __future__ import annotations

import json

import pytest

from codetrials.console.common import find_forbidden_keys
from codetrials.console.demo_state import DEMO_SCENARIOS, build_demo_state
from codetrials.console.schema import validate_state


def _strip_time(state: dict[str, object]) -> str:
    copy = dict(state)
    copy.pop("generated_at", None)
    return json.dumps(copy, sort_keys=True, default=str)


@pytest.mark.parametrize("scenario", list(DEMO_SCENARIOS))
def test_every_scenario_validates_and_is_source_free(scenario: str) -> None:
    state = build_demo_state(scenario)
    assert validate_state(state)["valid"], scenario
    assert state["mode"] == "local_demo"
    assert find_forbidden_keys(state) == []


def test_scenarios_are_deterministic() -> None:
    for scenario in DEMO_SCENARIOS:
        assert _strip_time(build_demo_state(scenario)) == _strip_time(build_demo_state(scenario))


def test_risky_scenario_has_critical_incident() -> None:
    state = build_demo_state("risky-agent-session")
    assert state["incidents"]
    assert state["incidents"][0]["severity_bucket"] == "critical"


def test_trust_review_shows_gaps() -> None:
    state = build_demo_state("trust-governance-review")
    assert state["trust"]["critical_gap_count"] == 1
    assert state["trust"]["trust_score_bucket"] == "low"


def test_proof_tamper_fails_verification() -> None:
    state = build_demo_state("proof-tamper")
    assert state["proofs"]["state"] == "console_proofs_invalid"
    actions = [a["action_category"] for a in state["recommended_next_actions"]]
    assert "verify_proof" in actions


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError, match="unknown demo scenario"):
        build_demo_state("nope")
