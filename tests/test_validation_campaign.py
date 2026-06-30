# pyright: reportArgumentType=false
"""Tests for the validation campaign model (Phase 10)."""

from __future__ import annotations

from codetrials.validation.campaign import (
    campaign_from_dict,
    explain_campaign,
    generate_by_category,
    generate_from_findings,
    validate_campaign,
)
from codetrials.validation.dsl import validate_scenario


def test_campaign_from_findings() -> None:
    findings = [{"category": "sqli"}, {"category": "auth"}]
    campaign = generate_from_findings("twin_x", findings)
    assert "sqli" in campaign.categories
    assert "broken_access_control" in campaign.categories
    assert "idor" in campaign.categories  # auto-added
    assert campaign.scenario_ids
    assert validate_campaign(campaign) == []


def test_campaign_by_category() -> None:
    campaign = generate_by_category("twin_x", "ssrf")
    assert campaign.categories == ("ssrf",)
    assert "ssrf-local-mock" in campaign.scenario_ids


def test_broken_access_control_adds_idor() -> None:
    campaign = generate_by_category("twin_x", "broken-access-control")
    assert "idor" in campaign.categories


def test_empty_findings_defaults() -> None:
    campaign = generate_from_findings("twin_x", [])
    assert "broken_access_control" in campaign.categories


def test_campaign_scenarios_are_valid_dsl() -> None:
    campaign = generate_from_findings("twin_x", [{"category": "auth"}])
    for scenario in campaign.scenarios:
        assert validate_scenario(scenario) == []


def test_roundtrip_and_explain() -> None:
    campaign = generate_by_category("twin_x", "sqli")
    reloaded = campaign_from_dict(campaign.to_dict())
    assert reloaded.scenario_ids == campaign.scenario_ids
    assert "Campaign" in explain_campaign(campaign)


def test_risk_is_high_for_critical_categories() -> None:
    assert generate_by_category("twin_x", "sqli").risk == "high"
