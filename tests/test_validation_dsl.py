# pyright: reportArgumentType=false
"""Tests for the safe validation DSL (Phase 9)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.validation.dsl import (
    ALLOWED_ACTIONS,
    DSLError,
    explain_scenario,
    load_scenario,
    parse_scenario,
    validate_scenario,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec" / "scenarios"


def test_valid_idor_scenario() -> None:
    scenario = load_scenario(_FIX / "idor-read.yaml")
    assert scenario.category == "idor"
    assert scenario.actors == ("user_a", "user_b")
    assert validate_scenario(scenario) == []
    assert scenario.expected_status == "denied"


def test_destructive_scenario_rejected() -> None:
    with pytest.raises(DSLError):
        load_scenario(_FIX / "destructive.yaml")


def test_destructive_action_guard() -> None:
    raw = {
        "id": "x", "category": "idor", "actors": ["user_a"],
        "steps": [{"as": "user_a", "action": "drop_table"}],
        "decision_on_failure": "block",
    }
    with pytest.raises(DSLError):
        parse_scenario(raw)


def test_disallowed_action_flagged() -> None:
    raw = {
        "id": "x", "category": "idor", "actors": ["user_a"],
        "steps": [{"as": "user_a", "action": "mine_bitcoin"}],
        "expected_secure_behavior": {"status": "denied", "allowed_statuses": [403]},
        "decision_on_failure": "block",
    }
    scenario = parse_scenario(raw)
    assert any("disallowed action" in p for p in validate_scenario(scenario))


def test_supported_categories() -> None:
    for category in ("broken_access_control", "sqli", "ssrf", "dependency_reachability"):
        raw = {
            "id": "x", "category": category, "actors": ["user_a"],
            "steps": [{"as": "user_a", "action": "request"}],
            "expected_secure_behavior": {"status": "denied", "allowed_statuses": [403]},
            "decision_on_failure": "block",
        }
        assert validate_scenario(parse_scenario(raw)) == []


def test_allowed_actions_are_safe() -> None:
    assert "read_object" in ALLOWED_ACTIONS
    assert "fetch_url" in ALLOWED_ACTIONS
    assert "delete_object" not in ALLOWED_ACTIONS


def test_explain() -> None:
    scenario = load_scenario(_FIX / "idor-read.yaml")
    text = explain_scenario(scenario)
    assert "Scenario idor-user-object-read" in text
    assert "No real targets, no harmful payloads" in text
