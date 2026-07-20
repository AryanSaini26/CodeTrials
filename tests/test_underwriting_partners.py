"""Phase 12: partner workspaces, isolation, assignments, and metrics."""

from __future__ import annotations

from codetrials.underwriting import (
    PARTNER_METRICS,
    PARTNER_ROLES,
    WORKFLOW_ASSIGNMENT_KINDS,
    PartnerAccessRequest,
    assert_underwriting_public_artifact,
    build_partner_dashboard_summary,
    build_partner_performance_summary,
    build_partner_workspace,
    build_workflow_assignments,
    evaluate_partner_access,
    record_source_free_collaboration,
)


def test_partner_workspace_roles_and_dashboard_sections_are_source_free() -> None:
    workspace = build_partner_workspace()

    assert set(workspace.roles) == set(PARTNER_ROLES)
    assert workspace.isolation_scope == "single_participant_single_portfolio_bucket"
    assert workspace.private_comments_retained_local is True
    assert {
        "submission_status",
        "evidence_completeness",
        "referral_queue",
        "conditions",
        "material_changes",
        "renewal_deadlines",
        "concentration",
        "incident_updates",
    } <= set(workspace.dashboard_sections)
    assert_underwriting_public_artifact(workspace.to_public_dict(), source="partner-workspace-test")


def test_partner_access_allows_only_same_participant_portfolio_role_and_artifact() -> None:
    workspace = build_partner_workspace(
        roles=["underwriter"],
        allowed_artifact_categories=["submission", "evidence"],
    )

    allowed = evaluate_partner_access(
        workspace=workspace,
        request=PartnerAccessRequest(
            role="underwriter",
            participant_bucket=workspace.participant_bucket,
            portfolio_bucket=workspace.portfolio_bucket,
            artifact_category="submission",
        ),
    )
    wrong_participant = evaluate_partner_access(
        workspace=workspace,
        request=PartnerAccessRequest(
            role="underwriter",
            participant_bucket="participant-bucket-other",
            portfolio_bucket=workspace.portfolio_bucket,
            artifact_category="submission",
        ),
    )
    wrong_portfolio = evaluate_partner_access(
        workspace=workspace,
        request=PartnerAccessRequest(
            role="underwriter",
            participant_bucket=workspace.participant_bucket,
            portfolio_bucket="portfolio-bucket-other",
            artifact_category="submission",
        ),
    )
    wrong_role = evaluate_partner_access(
        workspace=workspace,
        request=PartnerAccessRequest(
            role="broker",
            participant_bucket=workspace.participant_bucket,
            portfolio_bucket=workspace.portfolio_bucket,
            artifact_category="submission",
        ),
    )
    wrong_artifact = evaluate_partner_access(
        workspace=workspace,
        request=PartnerAccessRequest(
            role="underwriter",
            participant_bucket=workspace.participant_bucket,
            portfolio_bucket=workspace.portfolio_bucket,
            artifact_category="claims",
        ),
    )

    assert allowed.status == "allowed"
    assert wrong_participant.status == "denied"
    assert wrong_participant.reason == "cross_participant_access_denied"
    assert wrong_portfolio.status == "denied"
    assert wrong_portfolio.reason == "cross_portfolio_access_denied"
    assert wrong_role.status == "denied"
    assert wrong_role.reason == "role_not_assigned_to_workspace"
    assert wrong_artifact.status == "denied"
    assert wrong_artifact.reason == "artifact_category_not_allowed"


def test_workflow_assignments_cover_phase_12_review_queue() -> None:
    workspace = build_partner_workspace()
    assignments = build_workflow_assignments(workspace=workspace)

    assert [assignment.assignment_kind for assignment in assignments] == list(
        WORKFLOW_ASSIGNMENT_KINDS
    )
    by_kind = {assignment.assignment_kind: assignment for assignment in assignments}
    assert by_kind["submission_assignment"].assigned_role == "submission_analyst"
    assert by_kind["evidence_review"].assigned_role == "technical_reviewer"
    assert by_kind["technical_referral"].assigned_role == "underwriter"
    assert by_kind["portfolio_review"].assigned_role == "portfolio_analyst"
    assert by_kind["claims_evidence_request"].assigned_role == "claims_reviewer"
    assert all(assignment.status == "queued" for assignment in assignments)


def test_partner_dashboard_buckets_operational_counts() -> None:
    workspace = build_partner_workspace()
    dashboard = build_partner_dashboard_summary(
        workspace=workspace,
        submission_status_counts={"ready_for_review": 2, "underwriter_review": 1},
        evidence_completeness_percent=75,
        referral_queue_count=3,
        condition_count=6,
        material_change_count=1,
        renewal_deadline_days=10,
        concentration_status="moderate_concentration",
        incident_update_count=0,
    )

    assert dashboard.evidence_completeness_bucket == "partially_complete"
    assert dashboard.referral_queue_bucket == "medium"
    assert dashboard.conditions_bucket == "high"
    assert dashboard.material_changes_bucket == "low"
    assert dashboard.renewal_deadlines_bucket == "near_term"
    assert dashboard.incident_updates_bucket == "none"
    assert dashboard.concentration_status == "moderate_concentration"
    assert_underwriting_public_artifact(dashboard.to_public_dict(), source="dashboard-test")


def test_source_free_collaboration_record_excludes_private_comments() -> None:
    workspace = build_partner_workspace()
    assignment = build_workflow_assignments(
        workspace=workspace,
        assignment_kinds=["condition_review"],
    )[0]

    record = record_source_free_collaboration(
        workspace=workspace,
        assignment=assignment,
        public_summary_category="condition_exception_requested",
        artifact_hashes=["sha256:condition", "sha256:evidence"],
        private_comment_present=True,
    )

    public = record.to_public_dict()
    assert public["private_comment_present"] is True
    assert public["private_comment_retained_local"] is True
    assert "comment" not in public
    assert record.artifact_hashes == ["sha256:condition", "sha256:evidence"]


def test_partner_performance_metrics_use_observed_buckets_not_improvement_claims() -> None:
    workspace = build_partner_workspace()
    summary = build_partner_performance_summary(
        workspace=workspace,
        measurements={
            "time_to_evidence_completeness": 5,
            "time_to_referral": 1,
            "evidence_request_count": 4,
            "condition_count": 2,
            "renewal_preparation_time": None,
            "material_change_handling_time": 45,
            "customer_specific_work": 31,
        },
    )

    by_name = {metric["metric_name"]: metric for metric in summary.metrics}

    assert set(by_name) == set(PARTNER_METRICS)
    assert by_name["time_to_evidence_completeness"]["value_bucket"] == "one_week_or_less"
    assert by_name["time_to_referral"]["value_bucket"] == "same_day_or_less"
    assert by_name["evidence_request_count"]["value_bucket"] == "medium"
    assert by_name["renewal_preparation_time"]["value_bucket"] == "unavailable"
    assert by_name["renewal_preparation_time"]["observed_evidence_available"] is False
    assert by_name["material_change_handling_time"]["value_bucket"] == "more_than_one_month"
    assert by_name["customer_specific_work"]["value_bucket"] == "above_30_percent"
    assert all(metric["fabricated_improvement_claim"] is False for metric in summary.metrics)
    assert summary.exact_productivity_claim is False
