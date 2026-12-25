"""Shared AuditOps API, SDK, dashboard, and commercial-package projections."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field

from codetrials.auditops.capabilities import CapabilityScope, evaluate_applicability
from codetrials.auditops.capabilities.model import signed_scope_record
from codetrials.auditops.commercial import (
    AuditOpsCommercialEvidence,
    authority_boundary,
    evaluate_commercial_state,
)
from codetrials.auditops.cycles import (
    build_quarterly_testing_cycle,
    build_targeted_retest_plan,
)
from codetrials.auditops.engagements import create_engagement
from codetrials.auditops.execution import execute_plan
from codetrials.auditops.findings import (
    build_remediation_plan,
    create_finding,
    verify_remediation_evidence,
)
from codetrials.auditops.frameworks import public_readiness_profile
from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.plans import approve_plan, compile_test_plan
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.readiness import (
    auditops_readiness,
    auditops_readiness_summary,
    load_observed_commercial,
    overall_status,
)
from codetrials.auditops.records import (
    build_buyer_testing_summary,
    build_technical_testing_record,
    sign_technical_testing_record,
)
from codetrials.auditops.review import (
    build_default_reviewer_roster,
    build_evidence_sample,
    sign_reviewer_judgment,
)
from codetrials.auditops.testing import (
    build_adversarial_verdicts,
    build_conformance_suite,
    build_performance_summary,
    build_recovery_run,
)
from codetrials.auditops.underwriting import (
    build_agent_exposure_profile,
    build_control_effectiveness_export,
    build_incident_near_miss_export,
    build_insurance_boundary_document,
    build_underwriting_evidence_package,
)
from codetrials.auditops.workspaces import (
    build_enterprise_portfolio_view,
    build_partner_workspace,
)
from codetrials.exchange.common import hash_obj


class AuditOpsCommercialOffer(SourceFreeAuditOpsModel):
    """Source-free commercial offer package."""

    offer_id: str
    name: str
    target_customer: str
    included_workflow_steps: list[str] = Field(default_factory=list)
    pricing_hypothesis_cad: str
    human_evidence_required: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    offer_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-commercial-offer.json")
        return payload


def build_auditops_demo_summary(repo_root: Path | None = None) -> dict[str, object]:
    """Build one source-free local AuditOps projection for API, SDK, frontend, and tests."""

    scope = CapabilityScope(
        tool_use_capabilities=["code_editing", "test_execution"],
        credential_access=True,
        mcp_use=True,
        network_access=False,
    )
    engagement = create_engagement()
    scope_record = signed_scope_record(scope)
    applicability = evaluate_applicability(scope, engagement_id=engagement.engagement_id)
    plan = approve_plan(compile_test_plan(applicability.to_public_dict()), confirm=True)
    execution = execute_plan(plan, mode="fixture")
    evidence = build_evidence_sample(execution, method="risk_based", sample_size=3)
    roster = build_default_reviewer_roster()
    reviewer = next(
        assignment
        for assignment in roster.assignments
        if assignment.role == "independent_reviewer"
    )
    judgment = sign_reviewer_judgment(
        assignment=reviewer,
        judgment="accept_test_result",
        target_ref=execution.run_id,
    )
    finding = create_finding(
        control_id="auditops-control-secrets",
        test_id="test-secrets",
        evidence_hash=execution.result_hash,
        severity="medium",
        due_date="2026-10-01",
        reviewer_ref=reviewer.reviewer_ref,
    )
    remediation = build_remediation_plan(
        finding,
        action_category="tighten_secret_handling",
        target_date="2026-10-15",
    )
    remediation_evidence = verify_remediation_evidence(
        remediation,
        evidence_hash=hash_obj({"fixture": "remediation-evidence"}),
    )
    retest = build_targeted_retest_plan(
        source_run=execution,
        findings=[finding],
        remediation_plans=[remediation],
    )
    record = sign_technical_testing_record(
        build_technical_testing_record(
            engagement_id=engagement.engagement_id,
            subject_category=scope.agent_category,
            scope_hash=scope.scope_hash(),
            framework_versions=plan.framework_versions,
            test_plan=plan.to_public_dict(),
            execution_run=execution.to_public_dict(),
            evidence_samples=[evidence.to_public_dict()],
            findings=[finding.to_public_dict()],
            remediations=[remediation.to_public_dict()],
            retests=[retest.to_public_dict()],
            reviewer_actions=[judgment.to_public_dict()],
            validity_start="2026-07-01",
            validity_end="2026-10-01",
        )
    )
    cycle = build_quarterly_testing_cycle(
        artifact_hashes=[record.record_hash, execution.integrity_proof_hash],
        current_until="2026-10-01",
    )
    buyer_summary = build_buyer_testing_summary(record)
    partner = build_partner_workspace(
        client_refs=["client-fixture-a", "client-fixture-b"],
        testing_progress={"client-fixture-a": "record_signed", "client-fixture-b": "scoped"},
        finding_counts={"client-fixture-a": 1, "client-fixture-b": 0},
        remediation_counts={"client-fixture-a": 1, "client-fixture-b": 0},
    )
    portfolio = build_enterprise_portfolio_view(
        reviewed_agent_refs=["agent-coding-fixture"],
        current_testing_status={"agent-coding-fixture": "technical_testing_complete"},
        expiring_record_refs=[record.record_id],
        critical_finding_refs=[],
        open_exception_refs=[],
        material_change_refs=[],
        re_test_dates={"agent-coding-fixture": "2026-10-01"},
    )
    boundary = build_insurance_boundary_document()
    exposure = build_agent_exposure_profile(
        autonomy="supervised",
        authority="review_required",
        data_sensitivity="internal",
        tool_reach="code_and_tests",
        production_access="none",
    )
    control_effectiveness = build_control_effectiveness_export(
        tested_control="secrets",
        latest_result="passed_with_observations",
        open_finding=True,
    )
    incident = build_incident_near_miss_export(
        incident_id="incident-near-miss-fixture",
        event_category="blocked_secret_access",
        impact_category="none",
        near_miss=True,
        forensic_reference_hash=hash_obj({"fixture": "near-miss"}),
    )
    underwriting = build_underwriting_evidence_package(
        boundary=boundary,
        exposure_profile=exposure,
        controls=[control_effectiveness],
        incidents=[incident],
        technical_testing_record_hash=record.record_hash,
    )
    conformance = build_conformance_suite()
    adversarial = build_adversarial_verdicts()
    performance = build_performance_summary()
    recovery = build_recovery_run()
    checks = auditops_readiness(repo_root or Path.cwd())
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "artifact_type": "codetrials-auditops-demo-summary",
        "areas": {
            "engagement": engagement.to_public_dict(),
            "scope": scope_record,
            "frameworks": public_readiness_profile().to_public_dict(),
            "test_plans": plan.to_public_dict(),
            "runs": execution.to_public_dict(),
            "evidence": evidence.to_public_dict(),
            "reviews": {
                "roster": roster.to_public_dict(),
                "judgment": judgment.to_public_dict(),
            },
            "findings": finding.to_public_dict(),
            "remediation": {
                "plan": remediation.to_public_dict(),
                "evidence": remediation_evidence.to_public_dict(),
            },
            "re_tests": retest.to_public_dict(),
            "records": record.to_public_dict(),
            "cycles": cycle.to_public_dict(),
            "partners": {
                "workspace": partner.to_public_dict(),
                "portfolio": portfolio.to_public_dict(),
            },
            "buyer_verification": buyer_summary.to_public_dict(),
            "underwriting_export": underwriting.to_public_dict(),
            "readiness": {
                "overall_state": overall_status(repo_root or Path.cwd(), checks),
                "summary": auditops_readiness_summary(checks),
            },
        },
        "conformance": conformance.to_public_dict(),
        "adversarial": [verdict.to_public_dict() for verdict in adversarial],
        "performance": performance.to_public_dict(),
        "recovery": recovery.to_public_dict(),
        "commercial_offers": [offer.to_public_dict() for offer in build_commercial_offers()],
        "frontend_routes": frontend_routes(),
        "authority_boundary": authority_boundary(),
        "commercial_state": evaluate_commercial_state(
            load_observed_commercial(repo_root or Path.cwd()) or AuditOpsCommercialEvidence()
        ).model_dump(mode="json"),
        "privacy": "source-free AuditOps local product projection",
    }
    assert_auditops_public_artifact(payload, source="auditops-demo-summary.json")
    return payload


def build_commercial_offers() -> list[AuditOpsCommercialOffer]:
    """Return the four v4.6 commercial packages without claiming market proof."""

    workflow = [
        "scope",
        "plan",
        "execute",
        "review",
        "findings",
        "remediation",
        "retest",
        "signed_record",
        "quarterly_cycle_simulation",
    ]
    return [
        _offer(
            "vendor-readiness-assessment",
            "Vendor readiness assessment",
            "AI-agent vendor",
            workflow,
            "15000-30000",
            ["qualified vendor", "signed readiness assessment", "payment commitment"],
        ),
        _offer(
            "auditor-partner-pilot",
            "Auditor partner pilot",
            "independent audit or assurance firm",
            [*workflow, "partner portfolio"],
            "100000-250000 annual hypothesis",
            ["five assurance interviews", "qualified assurance partner"],
        ),
        _offer(
            "consultancy-partner-pilot",
            "Consultancy partner pilot",
            "AI security consultancy",
            [*workflow, "multi-client workspace"],
            "100000-250000 annual hypothesis",
            ["consultancy discovery", "partner workspace proposal"],
        ),
        _offer(
            "enterprise-continuous-testing-pilot",
            "Enterprise continuous testing pilot",
            "enterprise AI security reviewer",
            [*workflow, "buyer verification", "underwriting export"],
            "150000-350000 annual hypothesis",
            ["qualified enterprise opportunity", "recurring contract decision"],
        ),
    ]


def frontend_routes() -> list[dict[str, str]]:
    """Return the focused frontend route inventory required for the v4.6 demo."""

    routes = [
        ("engagement", "/auditops/engagement"),
        ("scope", "/auditops/scope"),
        ("plan", "/auditops/plan"),
        ("execution", "/auditops/execution"),
        ("evidence", "/auditops/evidence"),
        ("review", "/auditops/review"),
        ("findings", "/auditops/findings"),
        ("remediation", "/auditops/remediation"),
        ("re-test", "/auditops/retest"),
        ("record", "/auditops/record"),
        ("quarterly cycle", "/auditops/cycle"),
        ("partner portfolio", "/auditops/partners"),
    ]
    payload = [{"label": label, "route": route} for label, route in routes]
    assert_auditops_public_artifact(payload, source="auditops-frontend-routes.json")
    return payload


def _offer(
    offer_id: str,
    name: str,
    target_customer: str,
    steps: list[str],
    pricing: str,
    evidence: list[str],
) -> AuditOpsCommercialOffer:
    body = {
        "offer_id": offer_id,
        "target_customer": target_customer,
        "steps": steps,
        "pricing": pricing,
        "evidence": evidence,
    }
    offer = AuditOpsCommercialOffer(
        offer_id=offer_id,
        name=name,
        target_customer=target_customer,
        included_workflow_steps=steps,
        pricing_hypothesis_cad=pricing,
        human_evidence_required=evidence,
        limitations=[
            "pricing is a hypothesis, not field-proven revenue",
            (
                "technical testing only; no certification, accreditation, audit opinion, "
                "or insurance decision"
            ),
        ],
        offer_hash=hash_obj(body),
        reason_codes=["AUDITOPS_FIXTURE_RESEARCH_ONLY"],
    )
    offer.to_public_dict()
    return offer
