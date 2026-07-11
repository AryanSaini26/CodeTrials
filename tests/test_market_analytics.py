# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface analytics schema tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.analytics import (
    MARKET_ANALYTICS_CATEGORIES,
    events_to_jsonl,
    market_analytics_schema,
    parse_market_analytics_jsonl,
    sample_market_analytics_events,
    validate_market_analytics_jsonl,
    write_market_analytics_sample,
    write_market_analytics_schema,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_analytics_schema_contains_categories_and_privacy_description(
    tmp_path: Path,
) -> None:
    schema = market_analytics_schema()

    assert schema["title"] == "CodeTrials Public Launch Analytics Event"
    assert "URLs, IPs" in str(schema["description"])
    assert set(MARKET_ANALYTICS_CATEGORIES) >= {
        "landing_page_view",
        "demo_request_submitted",
        "proposal_sent_manual",
    }

    path = write_market_analytics_schema(tmp_path / "market-analytics-schema.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["$id"].endswith("market-analytics-event.schema.json")


def test_market_analytics_samples_are_source_free_and_cover_every_category(
    tmp_path: Path,
) -> None:
    events = sample_market_analytics_events()
    assert tuple(event.category for event in events) == MARKET_ANALYTICS_CATEGORIES

    jsonl = events_to_jsonl(events)
    assert "local_demo" in jsonl
    assert "source_free" in jsonl
    assert "@" not in jsonl
    assert "http" not in jsonl

    path = write_market_analytics_sample(tmp_path / "market-analytics-sample.jsonl")
    parsed = parse_market_analytics_jsonl(path.read_text(encoding="utf-8"))
    assert tuple(event.category for event in parsed) == MARKET_ANALYTICS_CATEGORIES
    assert validate_market_analytics_jsonl(path) == []


def test_market_analytics_validation_rejects_private_data_and_bad_json(
    tmp_path: Path,
) -> None:
    safe = sample_market_analytics_events()[0].model_dump(mode="json")

    unsafe_email = tmp_path / "email.jsonl"
    unsafe_email.write_text(
        json.dumps({**safe, "metadata": {"email": "buyer@example.invalid"}}) + "\n",
        encoding="utf-8",
    )
    assert "market analytics must remain source-free" in validate_market_analytics_jsonl(
        unsafe_email
    )[0]

    unsafe_url = tmp_path / "url.jsonl"
    unsafe_url.write_text(
        json.dumps({**safe, "metadata": {"landing": "https://example.invalid/demo"}}) + "\n",
        encoding="utf-8",
    )
    assert "market analytics must remain source-free" in validate_market_analytics_jsonl(
        unsafe_url
    )[0]

    unsafe_ip = tmp_path / "ip.jsonl"
    unsafe_ip.write_text(json.dumps({**safe, "metadata": {"ip": "192.168.0.1"}}) + "\n")
    assert "market analytics must remain source-free" in validate_market_analytics_jsonl(
        unsafe_ip
    )[0]

    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not-json}\n", encoding="utf-8")
    assert "invalid json" in validate_market_analytics_jsonl(bad)[0]


def test_market_analytics_cli_schema_sample_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "analytics", "--help"])
    assert help_result.exit_code == 0, help_result.output
    assert "schema" in help_result.output
    assert "sample" in help_result.output
    assert "validate" in help_result.output

    schema_result = runner.invoke(
        app,
        ["market", "analytics", "schema", "--out", "market-analytics-schema.json"],
    )
    assert schema_result.exit_code == 0, schema_result.output
    assert (root / "market-analytics-schema.json").is_file()

    sample_result = runner.invoke(
        app,
        ["market", "analytics", "sample", "--out", "market-analytics-sample.jsonl"],
    )
    assert sample_result.exit_code == 0, sample_result.output
    assert (root / "market-analytics-sample.jsonl").is_file()

    validate_result = runner.invoke(
        app,
        ["market", "analytics", "validate", "market-analytics-sample.jsonl"],
    )
    assert validate_result.exit_code == 0, validate_result.output

    missing_result = runner.invoke(app, ["market", "analytics", "validate", "missing.jsonl"])
    assert missing_result.exit_code == 1
    assert "not found" in missing_result.output
