"""v4.4.1 commercial offer, qualification, pricing, and template packaging.

This module narrows existing Commercial/Launch/Pilot assets into two sellable v4.4.1 offers:

* Agent Trust Readiness Assessment
* Continuous Agent Assurance Design-Partner Pilot

It records qualification and pricing rules as source-free public artifacts only.  Legal templates
are clearly labelled as templates requiring human legal review.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, cast

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange.privacy import contained_output_path

QualificationCondition = Literal[
    "real_protected_workflow",
    "real_security_owner",
    "real_deployment_blocker",
    "named_technical_champion",
    "named_decision_maker",
    "timeline_defined",
    "budget_discussed",
    "willing_to_sign_scope",
    "willing_to_pay",
    "data_boundary_accepted",
]

QUALIFICATION_CONDITIONS: tuple[QualificationCondition, ...] = (
    "real_protected_workflow",
    "real_security_owner",
    "real_deployment_blocker",
    "named_technical_champion",
    "named_decision_maker",
    "timeline_defined",
    "budget_discussed",
    "willing_to_sign_scope",
    "willing_to_pay",
    "data_boundary_accepted",
)


def agent_trust_readiness_assessment() -> dict[str, object]:
    """Return the five-day paid assessment package."""

    package: dict[str, object] = {
        "schema_version": "4.4.1",
        "name": "Agent Trust Readiness Assessment",
        "scope": [
            "five business days",
            "one external AI agent",
            "one protected GitHub, MCP, or CI workflow",
            "source-free Passport and evidence readiness review",
            "MCP, GitHub, or CI assurance review",
        ],
        "inputs": [
            "source-free agent description",
            "protected action category",
            "public verification material where available",
            "security blocker category",
            "existing approval or review workflow category",
        ],
        "timeline": [
            "day 1: scope and data boundary confirmation",
            "day 2: public artifact and verification readiness",
            "day 3: protected workflow and policy fit",
            "day 4: gap and remediation plan",
            "day 5: executive readout and pilot recommendation",
        ],
        "deliverables": [
            "source-free readiness report",
            "Passport and Signal readiness summary",
            "MCP/GitHub/CI assurance gap list",
            "remediation plan",
            "paid pilot recommendation",
        ],
        "privacy_boundaries": [
            "no source-code upload",
            "no prompts, raw logs, diffs, repository names, URLs, names, or emails in public "
            "reports",
            "private commercial notes remain under .codetrials/commercial/private/",
        ],
        "success_criteria": [
            "protected workflow is clearly defined",
            "evidence gap is documented",
            "readiness blockers are categorized",
            "paid pilot fit is recommended or rejected honestly",
        ],
        "pricing_placeholder": (
            "Pricing placeholder: founder-led paid assessment hypothesis; not a quote until a "
            "real buyer accepts a scoped order form."
        ),
        "limitations": [
            "not a compliance certification",
            "not a guarantee that an agent is safe",
            "does not prove willingness to pay unless the assessment itself is paid",
        ],
        "pilot_recommendation": (
            "Proceed to a Continuous Agent Assurance Design-Partner Pilot only when qualification "
            "conditions are met."
        ),
        "label": "local_demo",
    }
    assert_commercial_public_asset(package, source="agent-trust-readiness-assessment.json")
    return package


def continuous_assurance_design_partner_pilot() -> dict[str, object]:
    """Return the strict one-vendor/one-enterprise paid pilot package."""

    package: dict[str, object] = {
        "schema_version": "4.4.1",
        "name": "Continuous Agent Assurance Design-Partner Pilot",
        "scope_limits": {
            "vendors": 1,
            "enterprises": 1,
            "agents": 1,
            "protected_workflows": 1,
            "identity_sources": 1,
            "passports": 1,
            "signal_streams": 1,
            "duration": "fourteen to thirty days",
        },
        "required_scenarios": [
            "trusted baseline admission",
            "evidence becomes stale",
            "assurance objective becomes at risk",
            "delegated authority narrows",
            "Passport revoked",
            "issuer key compromised",
        ],
        "deliverables": [
            "vendor transmitter setup",
            "enterprise receiver setup",
            "Trust Bundle and relying-party policy",
            "permit admit/refuse/approval/revocation evidence",
            "technical report",
            "executive report",
            "annual production recommendation",
        ],
        "responsibilities": {
            "vendor": "public verification material, sandbox integration path, technical owner",
            "enterprise": "local policy owner, protected workflow owner, security-review owner",
            "codetrials": "source-free evidence, verification, reports, and teardown package",
        },
        "success_criteria": [
            "Passport verifies offline",
            "trust-status events verify",
            "local policy re-evaluates access",
            "revocation scenario produces evidence",
            "executive annual decision can be made",
        ],
        "pricing_placeholder": (
            "Pricing placeholder: paid design-partner hypothesis; discounts require explicit "
            "return commitments."
        ),
        "limitations": [
            "one protected workflow only",
            "configured commands and integrations are trusted during the pilot",
            "customer-specific engineering requires signed scope and payment commitment",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(package, source="design-partner-pilot.json")
    return package


def qualification_template() -> dict[str, object]:
    """Return an empty source-free qualification template."""

    template: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_account_id": "acct-example",
        "conditions": {condition: False for condition in QUALIFICATION_CONDITIONS},
        "notes": {
            "allowed": "Use buckets and categories only; real names and private notes stay local.",
            "private_storage": ".codetrials/commercial/private/",
        },
        "label": "local_demo",
    }
    assert_commercial_public_asset(template, source="qualification-template.json")
    return template


def evaluate_qualification(payload: dict[str, object]) -> dict[str, object]:
    """Evaluate strict pilot qualification from a source-free template."""

    raw_conditions = payload.get("conditions")
    conditions = (
        cast("dict[str, object]", raw_conditions) if isinstance(raw_conditions, dict) else {}
    )
    missing = [condition for condition in QUALIFICATION_CONDITIONS if not conditions.get(condition)]
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_account_id": str(payload.get("anonymous_account_id", "acct-unknown")),
        "qualified": not missing,
        "missing_conditions": missing,
        "decision": "qualified_for_paid_pilot" if not missing else "not_qualified",
        "reason_codes": (
            ["COMMERCIAL_QUALIFICATION_COMPLETE"]
            if not missing
            else ["COMMERCIAL_QUALIFICATION_MISSING_REQUIRED_CONDITIONS"]
        ),
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="qualification-result.json")
    return result


def pricing_and_concession_rules() -> dict[str, object]:
    """Return the v4.4.1 pricing and concession rules."""

    rules: dict[str, object] = {
        "schema_version": "4.4.1",
        "rules": [
            "First two paid design partners may receive limited founder pricing.",
            "Discounts require a return commitment.",
            "Return commitments may include reference permission, product feedback, partner "
            "introduction, or multi-year intent.",
            "Never discount solely because the prospect asks.",
            "Never promise unlimited custom work.",
            "Custom integration work must be separately scoped.",
        ],
        "discount_allowed_when": [
            "qualified protected workflow",
            "signed paid scope",
            "explicit return commitment",
            "customer-specific work remains separately scoped",
        ],
        "discount_blocked_when": [
            "unqualified account",
            "no budget discussion",
            "no signed scope path",
            "request is only price pressure",
            "unlimited custom work requested",
        ],
        "money_note": "All prices are hypotheses until a real buyer accepts a scoped order form.",
        "label": "local_demo",
    }
    assert_commercial_public_asset(rules, source="pricing-concession-rules.json")
    return rules


def commercial_templates() -> dict[str, str]:
    """Return labelled commercial templates. All require human legal review."""

    templates = {
        "mutual-nda-checklist.md": _template(
            "Mutual NDA Checklist",
            [
                "Confirm whether an NDA is required before private technical discussion.",
                "Confirm mutual confidentiality, exclusions, term, and permitted disclosures.",
                "Confirm no employer/customer names are used without authorization.",
            ],
        ),
        "pilot-scope-of-work.md": _template(
            "Pilot Scope Of Work",
            [
                "One vendor, one enterprise, one agent, one protected workflow.",
                "List technical responsibilities, support windows, and source-free evidence "
                "outputs.",
                "State that customer-specific engineering requires a signed change order.",
            ],
        ),
        "pilot-order-form.md": _template(
            "Pilot Order Form",
            [
                "Record pricing as an accepted scoped order, not an illustrative public claim.",
                "Record payment schedule, pilot duration, and termination terms.",
                "Reference the human-reviewed scope of work.",
            ],
        ),
        "security-responsibilities.md": _template(
            "Security Responsibilities",
            [
                "Vendor controls its signing identity and transmitter inputs.",
                "Enterprise controls local policy and protected action enforcement.",
                "CodeTrials provides source-free evidence and verification tooling.",
            ],
        ),
        "data-handling-schedule.md": _template(
            "Data Handling Schedule",
            [
                "Public artifacts contain hashes, buckets, reason codes, signatures, and "
                "limitations.",
                "Private notes and commercial details stay outside public repository artifacts.",
                "Deletion and teardown are confirmed with a source-free receipt.",
            ],
        ),
        "pilot-success-criteria.md": _template(
            "Pilot Success Criteria",
            [
                "Passport verifies offline.",
                "Signal events verify and drive local policy re-evaluation.",
                "Revocation and recovery scenarios produce evidence.",
                "Executive annual decision is recorded by humans.",
            ],
        ),
        "payment-schedule.md": _template(
            "Payment Schedule",
            [
                "Record deposit, milestone, and completion payment events in private data.",
                "Do not begin customer-specific implementation before payment commitment.",
            ],
        ),
        "termination.md": _template(
            "Termination",
            [
                "Define early termination trigger categories.",
                "Define teardown, artifact return, and deletion responsibilities.",
            ],
        ),
        "case-study-permission.md": _template(
            "Case Study Permission",
            [
                "Written permission is required before public reference use.",
                "Only approved customer categories, observed facts, and quotes may be used.",
                "Never fabricate ROI, incidents prevented, or production outcomes.",
            ],
        ),
        "annual-renewal-proposal.md": _template(
            "Annual Renewal Proposal",
            [
                "Offer only packages supported by observed pilot value.",
                "Separate additional protected workflows and business units as explicit options.",
            ],
        ),
    }
    for name, text in templates.items():
        assert_commercial_public_asset(text, source=name)
    return templates


def phase4_summary() -> dict[str, object]:
    """Return a source-free Phase 4 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "offer_pricing_qualification_legal_preparation",
        "tickets": [f"{index:03d}" for index in range(20, 25)],
        "offers": [
            agent_trust_readiness_assessment()["name"],
            continuous_assurance_design_partner_pilot()["name"],
        ],
        "qualification_conditions": list(QUALIFICATION_CONDITIONS),
        "template_count": len(commercial_templates()),
        "human_legal_review_required": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase4-summary.json")
    return summary


def write_commercial_templates(out_dir: Path) -> Path:
    """Write all commercial templates to ``out_dir``."""

    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)
    for name, text in commercial_templates().items():
        path = contained_output_path(target, target / name)
        _write_text(path, text)
    _write_json(contained_output_path(target, target / "template-manifest.json"), phase4_summary())
    return target


def write_offer_package(out_dir: Path) -> Path:
    """Write Phase 4 offer, qualification, pricing, and legal-template artifacts."""

    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "agent-trust-readiness-assessment.json": agent_trust_readiness_assessment(),
        "design-partner-pilot.json": continuous_assurance_design_partner_pilot(),
        "qualification-template.json": qualification_template(),
        "pricing-concession-rules.json": pricing_and_concession_rules(),
        "phase4-summary.json": phase4_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(contained_output_path(target, target / name), payload)
    write_commercial_templates(target / "templates")
    return target


def _template(title: str, bullets: list[str]) -> str:
    body = "\n".join(f"- {bullet}" for bullet in bullets)
    return (
        f"# {title}\n\n"
        "**Template only — human legal review required before use.**\n\n"
        f"{body}\n"
    )


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    _write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
