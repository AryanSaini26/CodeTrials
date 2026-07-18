# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 4: commercial offer package and qualification."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.offer_package import (
    QUALIFICATION_CONDITIONS,
    agent_trust_readiness_assessment,
    commercial_templates,
    continuous_assurance_design_partner_pilot,
    evaluate_qualification,
    phase4_summary,
    pricing_and_concession_rules,
    qualification_template,
    write_commercial_templates,
    write_offer_package,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_assessment_package_contains_required_phase4_sections() -> None:
    package = agent_trust_readiness_assessment()

    assert package["name"] == "Agent Trust Readiness Assessment"
    for key in (
        "scope",
        "inputs",
        "timeline",
        "deliverables",
        "privacy_boundaries",
        "success_criteria",
        "pricing_placeholder",
        "limitations",
        "pilot_recommendation",
    ):
        assert key in package
    assert "five business days" in str(package["scope"])
    assert "no source-code upload" in str(package["privacy_boundaries"])


def test_design_partner_pilot_is_strictly_limited() -> None:
    package = continuous_assurance_design_partner_pilot()
    limits = package["scope_limits"]

    assert isinstance(limits, dict)
    assert limits["vendors"] == 1
    assert limits["enterprises"] == 1
    assert limits["agents"] == 1
    assert limits["protected_workflows"] == 1
    assert limits["signal_streams"] == 1
    assert "issuer key compromised" in str(package["required_scenarios"])


def test_qualification_template_and_evaluation() -> None:
    template = qualification_template()
    conditions = template["conditions"]
    assert isinstance(conditions, dict)
    typed_conditions = cast("dict[str, object]", conditions)
    assert set(typed_conditions) == set(QUALIFICATION_CONDITIONS)

    blocked = evaluate_qualification(template)
    assert blocked["qualified"] is False
    assert blocked["decision"] == "not_qualified"
    missing = blocked["missing_conditions"]
    assert isinstance(missing, list)
    assert set(cast("list[object]", missing)) == set(QUALIFICATION_CONDITIONS)

    complete = {
        **template,
        "conditions": {condition: True for condition in QUALIFICATION_CONDITIONS},
    }
    allowed = evaluate_qualification(complete)
    assert allowed["qualified"] is True
    assert allowed["decision"] == "qualified_for_paid_pilot"


def test_pricing_rules_and_templates_require_commitments_and_legal_review(
    tmp_path: Path,
) -> None:
    rules = pricing_and_concession_rules()
    assert "Discounts require a return commitment." in str(rules["rules"])
    assert "unlimited custom work" in str(rules["discount_blocked_when"])

    templates = commercial_templates()
    assert "pilot-scope-of-work.md" in templates
    assert "human legal review required" in templates["pilot-order-form.md"].lower()
    assert "fabricate" in templates["case-study-permission.md"].lower()

    target = write_commercial_templates(tmp_path / "templates")
    assert (target / "pilot-scope-of-work.md").is_file()
    assert (target / "template-manifest.json").is_file()


def test_offer_package_writer_and_summary(tmp_path: Path) -> None:
    summary = phase4_summary()
    assert summary["tickets"] == ["020", "021", "022", "023", "024"]
    assert summary["human_legal_review_required"] is True

    target = write_offer_package(tmp_path / "offer")
    assert (target / "agent-trust-readiness-assessment.json").is_file()
    assert (target / "design-partner-pilot.json").is_file()
    assert (target / "qualification-template.json").is_file()
    assert (target / "templates" / "annual-renewal-proposal.md").is_file()


def test_commercial_offer_cli_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    assessment = runner.invoke(
        app, ["commercial", "offer", "assessment", "--out", "assessment.json"]
    )
    assert assessment.exit_code == 0, assessment.output
    assert (root / "assessment.json").is_file()

    pilot = runner.invoke(app, ["commercial", "offer", "pilot", "--out", "pilot.json"])
    assert pilot.exit_code == 0, pilot.output
    assert (root / "pilot.json").is_file()

    template_path = root / "qualification.json"
    template = runner.invoke(
        app,
        ["commercial", "offer", "qualification-template", "--out", str(template_path)],
    )
    assert template.exit_code == 0, template.output

    blocked = runner.invoke(app, ["commercial", "offer", "qualification-check", str(template_path)])
    assert blocked.exit_code == 1
    assert "not_qualified" in blocked.output

    payload = json.loads(template_path.read_text(encoding="utf-8"))
    payload["conditions"] = {condition: True for condition in QUALIFICATION_CONDITIONS}
    template_path.write_text(json.dumps(payload), encoding="utf-8")
    allowed = runner.invoke(app, ["commercial", "offer", "qualification-check", str(template_path)])
    assert allowed.exit_code == 0, allowed.output
    assert "qualified_for_paid_pilot" in allowed.output

    rules = runner.invoke(app, ["commercial", "offer", "pricing-rules"])
    assert rules.exit_code == 0, rules.output
    assert "Discounts require" in rules.output

    templates = runner.invoke(app, ["commercial", "offer", "templates", "--out", "templates"])
    assert templates.exit_code == 0, templates.output
    assert (root / "templates" / "pilot-order-form.md").is_file()

    package = runner.invoke(app, ["commercial", "offer", "package", "--out", "offer"])
    assert package.exit_code == 0, package.output
    assert (root / "offer" / "phase4-summary.json").is_file()

    summary = runner.invoke(app, ["commercial", "offer", "summary"])
    assert summary.exit_code == 0, summary.output
    assert "offer_pricing_qualification_legal_preparation" in summary.output
