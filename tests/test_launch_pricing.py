# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit pricing tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.pricing import (
    FORBIDDEN_REVENUE_CLAIMS,
    PRICING_TIER_ORDER,
    default_pricing_guide,
    load_pricing_json,
    pricing_json,
    pricing_markdown,
    validate_pricing_guide,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_pricing_default_schema_and_tiers() -> None:
    guide = default_pricing_guide()

    assert guide.posture == "suggested_early_stage"
    assert tuple(tier.id for tier in guide.tiers) == PRICING_TIER_ORDER
    assert {tier.id: tier.band for tier in guide.tiers} == {
        "feedback_call": "free",
        "design_partner": "free_to_2k",
        "early_paid_assessment": "2k_to_5k",
        "serious_paid_pilot": "5k_to_15k",
        "mid_market_assessment": "15k_to_50k",
        "continuous_monitoring_future": "25k_to_150k_annual",
    }
    assert validate_pricing_guide(guide) == ()


def test_launch_pricing_markdown_is_suggested_and_no_revenue_claims() -> None:
    markdown = pricing_markdown()
    lowered = markdown.lower()

    assert "suggested early-stage pricing" in lowered
    assert "not revenue forecasts" in lowered
    for claim in FORBIDDEN_REVENUE_CLAIMS:
        assert claim not in lowered


def test_launch_pricing_json_round_trips() -> None:
    text = pricing_json()
    payload = json.loads(text)
    guide = load_pricing_json(text)

    assert payload["posture"] == "suggested_early_stage"
    assert tuple(tier.id for tier in guide.tiers) == PRICING_TIER_ORDER


def test_launch_pricing_schema_rejects_invalid_band() -> None:
    payload = json.loads(pricing_json())
    payload["tiers"][0]["band"] = "guaranteed_revenue"

    with pytest.raises(ValueError, match=r"tiers\.0\.band"):
        load_pricing_json(json.dumps(payload))


def test_launch_pricing_schema_rejects_missing_tier() -> None:
    payload = json.loads(pricing_json())
    payload["tiers"] = payload["tiers"][:-1]

    with pytest.raises(ValueError, match="pricing tiers must be in required order"):
        load_pricing_json(json.dumps(payload))


def test_launch_pricing_cli_explain_and_export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    explained = runner.invoke(
        app,
        ["launch", "pricing", "explain", "--out", "pricing.md"],
    )
    assert explained.exit_code == 0, explained.output
    assert "Suggested early-stage pricing" in (root / "pricing.md").read_text(
        encoding="utf-8"
    )

    exported = runner.invoke(
        app,
        ["launch", "pricing", "export", "--out", "pricing.json"],
    )
    assert exported.exit_code == 0, exported.output
    guide = load_pricing_json((root / "pricing.json").read_text(encoding="utf-8"))
    assert tuple(tier.id for tier in guide.tiers) == PRICING_TIER_ORDER
