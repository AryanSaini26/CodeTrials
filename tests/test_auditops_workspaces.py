from __future__ import annotations

from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.workspaces import (
    build_buyer_verification_request,
    build_enterprise_portfolio_view,
    build_partner_performance_metrics,
    build_partner_workspace,
    evaluate_tenant_isolation,
)


def test_partner_workspace_is_source_free_and_multi_client() -> None:
    workspace = build_partner_workspace(
        client_refs=["client-a", "client-b"],
        engagement_templates=["agent-readiness-template"],
        reviewer_assignment_refs=["assign-independent-reviewer"],
        testing_progress={"client-a": "testing_in_progress", "client-b": "reviewer_review"},
        finding_counts={"client-a": 1, "client-b": 0},
        remediation_counts={"client-a": 1, "client-b": 0},
        billing_reference_categories=["readiness_assessment_fixed_fee"],
        portfolio_deadlines={"client-a": "2030-01-01"},
    )

    assert workspace.client_refs == ["client-a", "client-b"]
    assert workspace.billing_reference_hashes
    assert workspace.workspace_hash
    assert_auditops_public_artifact(workspace.to_public_dict(), source="workspace.json")


def test_tenant_isolation_denies_cross_client_and_allows_scoped_access() -> None:
    allowed = evaluate_tenant_isolation(
        actor_client_ref="client-a",
        requested_client_ref="client-a",
        reviewer_scope_refs=["client-a"],
    )
    denied = evaluate_tenant_isolation(
        actor_client_ref="client-a",
        requested_client_ref="client-b",
        reviewer_scope_refs=["client-a"],
    )

    assert allowed.decision == "allow"
    assert denied.decision == "deny"
    assert "AUDITOPS_PATH_OUTSIDE_WORKSPACE" in denied.reason_codes


def test_enterprise_portfolio_and_buyer_requests_are_source_free() -> None:
    portfolio = build_enterprise_portfolio_view(
        reviewed_agent_refs=["agent-a"],
        current_testing_status={"agent-a": "current"},
        expiring_record_refs=["ttr-expiring"],
        critical_finding_refs=["finding-critical"],
        open_exception_refs=["exception-open"],
        material_change_refs=["change-material"],
        re_test_dates={"agent-a": "2030-01-01"},
    )
    request = build_buyer_verification_request(
        buyer_ref="buyer-fixture",
        record_id="ttr-fixture",
        request_type="request_retesting",
        condition_category="renewal_condition",
    )

    assert portfolio.critical_finding_refs == ["finding-critical"]
    assert request.request_type == "request_retesting"
    assert request.condition_category == "renewal_condition"
    assert_auditops_public_artifact(portfolio.to_public_dict(), source="portfolio.json")


def test_partner_metrics_do_not_fabricate_missing_durations() -> None:
    unavailable = build_partner_performance_metrics(finding_count=2, client_work_count=3)
    measured = build_partner_performance_metrics(
        scope_hours=[2.0, 4.0],
        test_hours=[1.0],
        evidence_review_hours=[3.0],
        finding_count=2,
        remediation_hours=[5.0],
        re_test_successes=1,
        re_test_total=2,
        quarterly_completed=3,
        quarterly_total=4,
        client_work_count=3,
    )

    assert unavailable.time_to_scope_hours is None
    assert "time_to_scope_hours" in unavailable.unavailable_metrics
    assert measured.time_to_scope_hours == 3.0
    assert measured.re_test_success_rate == 0.5
    assert measured.quarterly_completion_rate == 0.75
