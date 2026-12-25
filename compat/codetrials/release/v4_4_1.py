"""v4.4.1 readiness — Commercial Proof + First Paid Continuous Assurance Pilot.

This readiness surface checks technical completion of the v4.4.1 commercial-proof sprint while
keeping human commercial proof separate. It can verify templates, gates, privacy guards, docs, and
source-free packs; it cannot complete interviews, signed scopes, paid pilots, annual contracts, or
references.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.4.1-commercial-proof-readiness"

TECHNICAL_SECTIONS: tuple[str, ...] = (
    "integration_audit",
    "release_artifact",
    "production_signer",
    "managed_signer_reference",
    "deployment_security",
    "backup_and_deletion",
    "public_landing_paths",
    "free_trust_check",
    "sample_evidence",
    "demo",
    "assessment_package",
    "pilot_package",
    "qualification",
    "private_pipeline",
    "discovery_tooling",
    "proposal_templates",
    "provisioning",
    "onboarding_doctor",
    "reporting",
    "privacy",
    "documentation",
)

HUMAN_SECTIONS: tuple[str, ...] = (
    "target_list_complete",
    "warm_introductions_requested",
    "outreach_started",
    "ten_vendor_interviews",
    "ten_enterprise_interviews",
    "market_gate_a",
    "qualified_bilateral_pair",
    "proposal_sent",
    "scope_signed",
    "payment_commitment",
    "pilot_started",
    "pilot_completed",
    "annual_proposal",
    "annual_decision",
    "annual_contract",
    "reference_permission",
    "second_qualified_opportunity",
)

_MODULES: tuple[str, ...] = (
    "proof_sprint.py",
    "production_pilot.py",
    "public_trust.py",
    "offer_package.py",
    "founder_pipeline.py",
    "founder_outreach.py",
    "discovery_validation.py",
    "design_partner.py",
    "pilot_onboarding.py",
    "pilot_execution.py",
    "annual_conversion.py",
    "repeatability.py",
    "privacy.py",
)

_DOCS: tuple[str, ...] = (
    "docs/company/v4.4.1-commercial-proof-rfc.md",
    "docs/company/founder-led-sales-playbook.md",
    "docs/company/ideal-customer-profile.md",
    "docs/company/paid-design-partner-program.md",
    "docs/company/pricing-hypotheses.md",
    "docs/company/commercial-decision-gates.md",
    "docs/company/90-day-operating-plan.md",
    "docs/company/million-arr-model.md",
    "docs/company/repeatability-and-million-arr-path.md",
    "docs/sales/vendor-discovery-guide.md",
    "docs/sales/enterprise-discovery-guide.md",
    "docs/sales/qualification-scorecard.md",
    "docs/sales/outreach-playbook.md",
    "docs/sales/demo-call-playbook.md",
    "docs/sales/objection-handling.md",
    "docs/sales/pilot-close-playbook.md",
    "docs/sales/annual-conversion-playbook.md",
    "docs/security/production-pilot-security-review.md",
    "docs/security/customer-data-boundaries.md",
    "docs/security/key-management-production-boundary.md",
    "docs/security/pilot-deletion-runbook.md",
    "docs/commercial/pilot-sow-template.md",
    "docs/commercial/pilot-order-form-template.md",
    "docs/commercial/pilot-success-criteria.md",
    "docs/commercial/executive-readout-template.md",
    "docs/commercial/case-study-permission-template.md",
    "docs/commercial/annual-conversion-and-reference.md",
    "docs/engineering/v4.4.1-integration-map.md",
    "docs/engineering/v4.4.1-progress.md",
    "docs/engineering/v4.4.1-readiness.md",
)

_TESTS: tuple[str, ...] = (
    "tests/test_commercial_proof_sprint.py",
    "tests/test_commercial_production_pilot.py",
    "tests/test_commercial_public_trust.py",
    "tests/test_commercial_offer_package.py",
    "tests/test_commercial_founder_pipeline.py",
    "tests/test_commercial_founder_outreach.py",
    "tests/test_commercial_discovery_validation.py",
    "tests/test_commercial_design_partner.py",
    "tests/test_commercial_pilot_onboarding.py",
    "tests/test_commercial_pilot_execution.py",
    "tests/test_commercial_annual_conversion.py",
    "tests/test_commercial_repeatability.py",
    "tests/test_release_v4_4_1.py",
)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(human)" in check.name or "(optional)" in check.name


def _file_check(repo_root: Path, section: str, name: str, relative: str) -> ReadinessCheck:
    ok = (repo_root / relative).is_file()
    return ReadinessCheck(
        f"{section}: {name}",
        "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing",
    )


def _contains_check(
    repo_root: Path,
    section: str,
    name: str,
    relative: str,
    needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} contains required markers"
        if ok
        else (
            f"{relative} missing {', '.join(missing)}"
            if path.is_file()
            else f"{relative} missing"
        )
    )
    return ReadinessCheck(f"{section}: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"technical: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"technical: {name}", "ok", detail)


def technical_checks(repo_root: Path) -> list[ReadinessCheck]:
    """Return v4.4.1 technical readiness checks."""

    checks: list[ReadinessCheck] = []
    for module in _MODULES:
        checks.append(
            _file_check(
                repo_root,
                "technical",
                f"module {module}",
                f"compat/codetrials/commercial/{module}",
            )
        )
    for doc in _DOCS:
        checks.append(_file_check(repo_root, "technical", f"doc {Path(doc).name}", doc))
    for test in _TESTS:
        checks.append(_file_check(repo_root, "technical", f"test {Path(test).name}", test))
    checks.extend(
        (
            _contains_check(
                repo_root,
                "technical",
                "CLI namespace",
                "compat/codetrials/cli.py",
                (
                    "commercial_proof_sprint_app",
                    "commercial_repeatability_app",
                    "commercial_annual_conversion_app",
                    "v4_4_1_app",
                ),
            ),
            _contains_check(
                repo_root,
                "technical",
                "private commercial gitignore",
                ".gitignore",
                (".codetrials/commercial/private/",),
            ),
            _contains_check(
                repo_root,
                "technical",
                "progress hard stop",
                "docs/engineering/v4.4.1-progress.md",
                ("Phase 13", "Next human action"),
            ),
            _contains_check(
                repo_root,
                "technical",
                "changelog",
                "CHANGELOG.md",
                ("Commercial Proof + First Paid Continuous Assurance Pilot",),
            ),
            _call_check("feature-freeze gate", _feature_freeze_check),
            _call_check("production signer boundary", _production_signing_check),
            _call_check("pilot onboarding doctor", lambda: _pilot_onboarding_check(repo_root)),
            _call_check("Market Gate A/B/C evaluators", _market_gates_check),
            _call_check("commercial-validation-failure gate", _validation_failure_check),
            _call_check("repeatability custom-work threshold", _repeatability_check),
            _call_check("commercial privacy guard", _privacy_check),
        )
    )
    return checks


def observed_commercial(repo_root: Path) -> Mapping[str, object] | None:
    """Load source-free human commercial evidence, when Aryan has recorded it."""

    path = repo_root / ".codetrials" / "commercial" / "latest" / "observed-commercial.json"
    if not path.is_file():
        return None
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    data = cast("dict[str, object]", raw)
    assert_commercial_public_asset(data, source="observed-commercial.json")
    return data


def human_checks(observed: Mapping[str, object] | None) -> list[ReadinessCheck]:
    """Return human commercial proof checks as warnings unless evidence is present."""

    values = observed or {}
    return [
        ReadinessCheck(
            f"commercial (human): {section}",
            "ok" if values.get(section) else "warn",
            (
                "observed evidence supplied"
                if values.get(section)
                else "human field work not recorded"
            ),
        )
        for section in HUMAN_SECTIONS
    ]


def v4_4_1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the full v4.4.1 readiness checklist."""

    observed = observed_commercial(repo_root)
    return [*technical_checks(repo_root), *human_checks(observed)]


def overall_status(checks: list[ReadinessCheck], *, observed: Mapping[str, object] | None) -> str:
    """Return the v4.4.1 status without treating technical readiness as commercial proof."""

    technical = [check for check in checks if check.name.startswith("technical:")]
    if any(check.status == "fail" for check in technical):
        return "technically_incomplete"
    values = observed or {}
    if values.get("commercial_validation_failed"):
        return "commercial_validation_failed"
    if all(values.get(section) for section in HUMAN_SECTIONS):
        return "commercially_proven"
    if values.get("pilot_started"):
        return "pilot_in_progress"
    if values.get("payment_commitment"):
        return "paid_pilot_ready"
    return "technically_ready_human_work_required"


def v4_4_1_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_4_1_readiness_markdown(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    summary = v4_4_1_readiness_summary(checks)
    observed = observed_commercial(repo_root)
    status = overall_status(checks, observed=observed)
    lines = [
        "# CodeTrials v4.4.1 readiness",
        "",
        f"**Overall status:** `{status}`",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |"
        )
    lines.extend(
        (
            "",
            "Technical readiness and human commercial proof are intentionally separate. This "
            "report can show that the v4.4.1 assets, gates, privacy boundaries, and readiness "
            "checks work, but it cannot claim target lists, outreach, interviews, paid pilots, "
            "annual contracts, or references until Aryan records real source-free field evidence.",
            "",
            "Hard stop after technical readiness: do not begin v4.5. Only implement "
            "security-review findings, deployment blockers, reliability defects, standards "
            "corrections, or requirements explicitly blocking the active paid pilot.",
        )
    )
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    """Write source-free JSON, Markdown, and offline HTML readiness reports."""

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    observed = observed_commercial(repo_root)
    summary = v4_4_1_readiness_summary(checks)
    status = overall_status(checks, observed=observed)
    payload: dict[str, object] = {
        "milestone": "v4.4.1",
        "name": "Commercial Proof + First Paid Continuous Assurance Pilot",
        "overall_status": status,
        "technical_sections": list(TECHNICAL_SECTIONS),
        "human_sections": list(HUMAN_SECTIONS),
        "summary": summary,
        "checks": [
            {
                "name": check.name,
                "status": check.status,
                "required": not _is_optional(check),
                "detail": check.detail,
            }
            for check in checks
        ],
        "hard_stop": (
            "after technical readiness, do not begin v4.5; pursue real paid pilot evidence"
        ),
        "next_human_action": (
            "Build the first fifty-account target list and send the first ten personalized "
            "founder-led outreach messages before writing another product feature."
        ),
        "privacy": "source-free readiness; private commercial data stays gitignored",
    }
    assert_commercial_public_asset(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown = v4_4_1_readiness_markdown(repo_root, checks)
    assert_commercial_public_asset(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.4.1 Commercial Proof readiness</title></head><body>"
        f"<h1>CodeTrials v4.4.1 readiness</h1><p>Overall status: {html.escape(status)}</p>"
        "<p>Technical readiness is separate from human commercial proof.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    assert_commercial_public_asset(document, source=f"{REPORT_STEM}.html")
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory


def _feature_freeze_check() -> str:
    from codetrials.commercial.proof_sprint import (
        FeatureFreezeRequest,
        evaluate_feature_request,
    )

    blocked = evaluate_feature_request(
        FeatureFreezeRequest(
            requesting_account="acct-example",
            current_pipeline_stage="researched",
            blocked_pilot_step="pilot provisioning",
            existing_workaround="manual review",
            reason_current_platform_cannot_solve="unknown",
            security_effect="unknown",
            approval_status="unreviewed",
        )
    )
    if blocked.decision != "feature_blocked":
        raise ValueError("feature freeze did not fail closed")
    return "feature-freeze gate fails closed without qualified account approval"


def _production_signing_check() -> str:
    from codetrials.commercial.production_pilot import (
        development_signing_check,
        fixture_signing_check,
        gcp_kms_reference_check,
    )

    if development_signing_check().allowed or fixture_signing_check().allowed:
        raise ValueError("development or fixture signing allowed in production")
    if not gcp_kms_reference_check()["signing_allowed"]:
        raise ValueError("managed signing reference was not available")
    return "production mode refuses dev/fixture signers and managed-signing reference works"


def _pilot_onboarding_check(repo_root: Path) -> str:
    from codetrials.commercial.pilot_onboarding import (
        ONBOARDING_CHECKS,
        onboarding_doctor,
        provision_bilateral_pilot,
    )

    with tempfile.TemporaryDirectory(prefix="codetrials-v441-onboarding-") as tmp:
        fixture_root = Path(tmp)
        provision_bilateral_pilot(fixture_root)
        result = onboarding_doctor(fixture_root)
    checks_raw = result.get("checks")
    if not isinstance(checks_raw, list):
        raise ValueError(f"pilot onboarding doctor missing checks for {repo_root.name}")
    checks = cast("list[object]", checks_raw)
    names = {
        str(cast("Mapping[str, object]", check).get("name", ""))
        for check in checks
        if isinstance(check, Mapping)
    }
    if names != set(ONBOARDING_CHECKS):
        raise ValueError("pilot onboarding doctor does not cover required checks")
    if result["state"] not in ("onboarding_ready", "onboarding_blocked"):
        raise ValueError("pilot onboarding doctor returned an unknown state")
    return (
        "pilot onboarding doctor covers signing, Passport, policy, streams, storage, privacy, "
        "reports, and reports blocked prerequisites without live actions"
    )


def _market_gates_check() -> str:
    from codetrials.commercial.annual_conversion import GATE_C_REQUIREMENTS, market_gate_c
    from codetrials.commercial.design_partner import GATE_B_REQUIREMENTS, market_gate_b
    from codetrials.commercial.discovery_validation import market_gate_a

    scorecards = [
        {
            "persona": "agent_vendor" if index < 10 else "enterprise_security",
            "qualified_buyer_profile": True,
            "scores": {
                "pain_severity": 5,
                "pain_recency": 5,
                "business_consequence": 5,
                "current_workaround": 5,
                "buyer_authority": 5,
                "budget_availability": 5,
                "deployment_timeline": 5,
                "technical_fit": 5,
                "willingness_to_pilot": 5,
                "willingness_to_pay": 5,
            },
            "evidence_flags": {
                "meaningful_current_problem": True,
                "technical_followup_requested": index < 3,
                "named_deployment_or_deal": index < 2,
                "credible_budget_path": index == 0,
            },
        }
        for index in range(20)
    ]
    gate_a = market_gate_a(scorecards)
    gate_b = market_gate_b({"requirements": {key: True for key in GATE_B_REQUIREMENTS}})
    gate_c = market_gate_c(
        {
            "requirements": {key: True for key in GATE_C_REQUIREMENTS},
            "strong_proof_requirements": {
                "annual_contract_signed": False,
                "reference_permission_granted": False,
                "second_prospect_same_motion": False,
            },
        }
    )
    if not (gate_a["passed"] and gate_b["passed"] and gate_c["commercial_proof"]):
        raise ValueError("one of the commercial decision gates failed")
    return "Market Gates A, B, and C evaluate source-free evidence"


def _validation_failure_check() -> str:
    from codetrials.commercial.proof_sprint import (
        CommercialValidationFailureInput,
        evaluate_commercial_validation_failure,
    )

    result = evaluate_commercial_validation_failure(
        CommercialValidationFailureInput(
            qualified_interviews=40,
            no_credible_payer_exists=True,
            no_paid_pilot_signature=True,
        )
    )
    if not result["failed"]:
        raise ValueError("commercial-validation-failure gate did not fail")
    return (
        "commercial-validation-failure gate closes the sprint after enough negative field evidence"
    )


def _repeatability_check() -> str:
    from codetrials.commercial.repeatability import measure_customer_specific_work

    result = measure_customer_specific_work(
        {
            "entries": [
                {"category": "core_reusable", "hours": 10},
                {"category": "configuration", "hours": 5},
                {"category": "customer_specific", "hours": 5},
            ]
        }
    )
    if not result["scale_ready"]:
        raise ValueError("repeatability custom-work threshold failed")
    return "repeatability measurement stays scale-ready below the custom-work threshold"


def _privacy_check() -> str:
    from codetrials.commercial.privacy import is_honestly_framed

    if is_honestly_framed("Our customers include major enterprises."):
        raise ValueError("privacy/honesty guard accepted fabricated customer language")
    if not is_honestly_framed("Pricing hypothesis: CAD one-million ARR scenario for planning."):
        raise ValueError("privacy/honesty guard rejected honest planning language")
    return (
        "commercial privacy guard rejects fabricated customer claims and accepts labelled planning"
    )
