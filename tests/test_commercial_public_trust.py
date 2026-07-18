# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 3: narrow public trust surface."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.public_trust import (
    PUBLIC_ANALYTICS_CATEGORIES,
    build_sample_evidence_package,
    build_trust_readiness_check,
    landing_sections,
    parse_public_trust_analytics_jsonl,
    phase3_summary,
    primary_message,
    public_trust_analytics_schema,
    public_trust_events_to_jsonl,
    render_landing_markdown,
    render_three_minute_demo_script,
    sample_public_trust_analytics_events,
    validate_public_trust_analytics_jsonl,
    write_public_trust_analytics_sample,
    write_public_trust_analytics_schema,
    write_sample_evidence_package,
    write_trust_readiness_check,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_primary_message_is_narrow_and_not_platform_sprawl() -> None:
    message = primary_message()

    assert message == (
        "CodeTrials independently proves whether an external AI agent remains trustworthy enough "
        "for a protected enterprise action."
    )
    assert "dozens" not in message.lower()
    assert "platform" not in message.lower()


def test_vendor_and_enterprise_landing_paths_cover_required_phase3_points() -> None:
    vendor = landing_sections("vendor")
    enterprise = landing_sections("enterprise")
    combined = json.dumps({"vendor": vendor, "enterprise": enterprise}, sort_keys=True)

    for phrase in (
        "deals stall",
        "source code",
        "enterprise remains in control",
        "paid pilot tests",
        "independently",
        "local relying-party policy",
        "MCP",
        "GitHub",
        "revoked",
        "security-review",
    ):
        assert phrase.lower() in combined.lower()

    markdown = render_landing_markdown("vendor")
    assert "# CodeTrials Vendor Trust Path" in markdown
    assert "Request a source-free pilot scoping call." in markdown


def test_trust_readiness_check_uses_public_fixtures_and_no_source_upload(
    tmp_path: Path,
) -> None:
    report = build_trust_readiness_check()

    assert report["name"] == "CodeTrials Agent Trust Readiness Check"
    assert report["requires_source_code_upload"] is False
    assert report["overall_status"] == "passed"
    assert "paid Agent Trust Readiness Assessment" in str(report["paid_assessment_cta"])
    assert "our customers" not in json.dumps(report).lower()
    assert "used in production" not in json.dumps(report).lower()

    target = write_trust_readiness_check(tmp_path / "trust-check")
    assert (target / "readiness-report.json").is_file()
    assert (target / "readiness-report.md").is_file()
    written = json.loads((target / "readiness-report.json").read_text(encoding="utf-8"))
    assert written["overall_status"] == "passed"


def test_sample_evidence_package_contains_required_artifacts_and_limitations(
    tmp_path: Path,
) -> None:
    package = build_sample_evidence_package()

    required = {
        "sample_assurance_passport",
        "sample_trust_status_event",
        "sample_enterprise_decision",
        "sample_revoked_permit",
        "sample_signal_response_receipt",
        "sample_executive_report",
        "verification_instructions",
        "honest_limitations",
    }
    assert required <= set(package)
    assert package["sample"] is True
    assert "not a compliance certification" in str(package["honest_limitations"])
    assert "used in production" not in json.dumps(package).lower()

    target = write_sample_evidence_package(tmp_path / "sample")
    for filename in (
        "sample-assurance-passport.dsse.json",
        "sample-trust-status-event.json",
        "sample-enterprise-decision.json",
        "sample-revoked-permit.json",
        "sample-signal-response-receipt.json",
        "sample-executive-report.json",
        "verification-instructions.md",
    ):
        assert (target / filename).is_file()


def test_three_minute_demo_script_has_commands_and_human_boundary() -> None:
    script = render_three_minute_demo_script()

    assert "uv run codetrials commercial public-trust readiness-check" in script
    assert "uv run codetrials commercial public-trust sample-evidence" in script
    assert "Aryan must perform real outreach" in script
    assert ".codetrials/commercial/private" in script


def test_public_trust_analytics_schema_samples_and_validation(tmp_path: Path) -> None:
    schema = public_trust_analytics_schema()
    assert schema["title"] == "CodeTrials Public Trust Analytics Event"
    assert "Do not collect identifiers" in str(schema["description"])

    events = sample_public_trust_analytics_events()
    assert tuple(event.category for event in events) == PUBLIC_ANALYTICS_CATEGORIES
    jsonl = public_trust_events_to_jsonl(events)
    parsed = parse_public_trust_analytics_jsonl(jsonl)
    assert tuple(event.category for event in parsed) == PUBLIC_ANALYTICS_CATEGORIES

    schema_path = write_public_trust_analytics_schema(tmp_path / "schema.json")
    sample_path = write_public_trust_analytics_sample(tmp_path / "sample.jsonl")
    assert json.loads(schema_path.read_text(encoding="utf-8"))["$id"].startswith("codetrials")
    assert validate_public_trust_analytics_jsonl(sample_path) == []

    unsafe = tmp_path / "unsafe.jsonl"
    unsafe.write_text(
        json.dumps({
            **events[0].model_dump(mode="json"),
            "metadata": {"email": "buyer@example.invalid"},
        }) + "\n",
        encoding="utf-8",
    )
    assert "source-free" in validate_public_trust_analytics_jsonl(unsafe)[0]

    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    assert "contains no events" in validate_public_trust_analytics_jsonl(empty)[0]


def test_phase3_summary_names_all_public_assets() -> None:
    summary = phase3_summary()

    assert summary["tickets"] == ["013", "014", "015", "016", "017", "018", "019"]
    assert summary["source_code_upload_required"] is False
    assert "Agent Trust Readiness Check" in str(summary["public_assets"])


def test_public_trust_cli_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    message = runner.invoke(app, ["commercial", "public-trust", "message"])
    assert message.exit_code == 0, message.output
    assert "protected enterprise action" in message.output

    landing = runner.invoke(
        app,
        [
            "commercial",
            "public-trust",
            "landing",
            "--audience",
            "enterprise",
            "--out",
            "enterprise.md",
        ],
    )
    assert landing.exit_code == 0, landing.output
    assert (root / "enterprise.md").is_file()

    check = runner.invoke(
        app,
        ["commercial", "public-trust", "readiness-check", "--out", "trust-check"],
    )
    assert check.exit_code == 0, check.output
    assert (root / "trust-check" / "readiness-report.json").is_file()

    sample = runner.invoke(
        app,
        ["commercial", "public-trust", "sample-evidence", "--out", "sample"],
    )
    assert sample.exit_code == 0, sample.output
    assert (root / "sample" / "sample-executive-report.json").is_file()

    script = runner.invoke(
        app,
        ["commercial", "public-trust", "demo-script", "--out", "demo.md"],
    )
    assert script.exit_code == 0, script.output
    assert (root / "demo.md").is_file()

    analytics = runner.invoke(
        app,
        ["commercial", "public-trust", "analytics-sample", "--out", "analytics.jsonl"],
    )
    assert analytics.exit_code == 0, analytics.output

    validate = runner.invoke(
        app,
        ["commercial", "public-trust", "analytics-validate", "analytics.jsonl"],
    )
    assert validate.exit_code == 0, validate.output

    bad = runner.invoke(
        app,
        ["commercial", "public-trust", "landing", "--audience", "broad-platform"],
    )
    assert bad.exit_code == 2
