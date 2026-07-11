# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface demo request tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.demo_request import (
    DemoRequest,
    create_demo_request_sample,
    demo_request_schema,
    load_demo_request,
    write_demo_request_sample,
    write_demo_request_schema,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_demo_request_schema_contains_public_safe_fields(tmp_path: Path) -> None:
    schema = demo_request_schema()
    required = set(cast(list[str], schema["required"]))

    assert schema["title"] == "CodeTrials Public Launch Demo Request"
    assert "names, emails" in str(schema["description"])
    assert {
        "persona_category",
        "company_size_bucket",
        "industry_bucket",
        "agent_usage",
        "github_agent_pr_usage",
        "mcp_usage",
        "ci_usage",
        "security_review_need",
        "privacy_requirements",
        "pilot_interest",
        "preferred_next_step",
    }.issubset(required)
    path = write_demo_request_schema(tmp_path / "demo-request-schema.json")
    assert json.loads(path.read_text(encoding="utf-8"))["title"] == schema["title"]


def test_market_demo_request_samples_are_persona_specific_and_source_free(tmp_path: Path) -> None:
    appsec = create_demo_request_sample("appsec")
    platform = create_demo_request_sample("platform")
    startup = create_demo_request_sample("startup-cto")

    assert appsec.persona_category == "appsec"
    assert appsec.security_review_need == "high"
    assert platform.persona_category == "platform_lead"
    assert startup.persona_category == "startup_cto"
    assert startup.preferred_next_step == "discovery_call"
    assert "source_free" in appsec.privacy_requirements

    path = write_demo_request_sample(tmp_path / "demo-request.json", persona="appsec")
    assert load_demo_request(path) == appsec


def test_market_demo_request_rejects_invalid_missing_private_and_extra(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_demo_request(tmp_path / "missing.json")

    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid demo request json"):
        load_demo_request(malformed)

    raw = create_demo_request_sample("appsec").model_dump(mode="json")
    del raw["mcp_usage"]
    missing = tmp_path / "missing-field.json"
    missing.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="mcp_usage"):
        load_demo_request(missing)

    extra = create_demo_request_sample("appsec").model_dump(mode="json")
    extra["email"] = "buyer@example.invalid"
    extra_path = tmp_path / "extra.json"
    extra_path.write_text(json.dumps(extra), encoding="utf-8")
    with pytest.raises(ValueError, match="extra_forbidden"):
        load_demo_request(extra_path)

    private = create_demo_request_sample("appsec").model_dump(mode="json")
    private["privacy_requirements"] = ["source_free", "review https://example.invalid"]
    private_path = tmp_path / "private.json"
    private_path.write_text(json.dumps(private), encoding="utf-8")
    with pytest.raises(ValueError, match="source-free"):
        load_demo_request(private_path)

    with pytest.raises(ValueError, match="unsupported demo request persona"):
        create_demo_request_sample("unknown-persona")


def test_market_demo_request_model_requires_no_real_contact_fields() -> None:
    sample = create_demo_request_sample("developer_productivity").model_dump(mode="json")

    forbidden = {"name", "email", "company_name", "url", "repo_url", "repository_name"}
    assert not forbidden.intersection(sample)
    assert DemoRequest.model_validate(sample).persona_category == "developer_productivity"


def test_market_demo_request_cli_schema_sample_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "demo-request", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("schema", "sample", "validate"):
        assert command in help_result.output

    schema_result = runner.invoke(
        app,
        ["market", "demo-request", "schema", "--out", "demo-request-schema.json"],
    )
    assert schema_result.exit_code == 0, schema_result.output
    assert (root / "demo-request-schema.json").is_file()

    sample_result = runner.invoke(
        app,
        [
            "market",
            "demo-request",
            "sample",
            "--persona",
            "appsec",
            "--out",
            "demo-request.json",
        ],
    )
    assert sample_result.exit_code == 0, sample_result.output
    payload = json.loads((root / "demo-request.json").read_text(encoding="utf-8"))
    assert payload["persona_category"] == "appsec"

    validate_result = runner.invoke(
        app,
        ["market", "demo-request", "validate", "demo-request.json"],
    )
    assert validate_result.exit_code == 0, validate_result.output
    assert "Demo request valid" in validate_result.output

    bad_result = runner.invoke(app, ["market", "demo-request", "validate", "missing.json"])
    assert bad_result.exit_code == 1
    assert "not found" in bad_result.output
