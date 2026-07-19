"""Deterministic source-free v4.7 north-star underwriting demo."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from codetrials.underwriting.models import (
    ConditionStatus,
    PortfolioStatus,
    RiskSelectionRecommendation,
    SourceFreeUnderwritingModel,
    SubmissionStatus,
)
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

NORTH_STAR_SCENARIO = "broker-evaluates-coding-agent"


class UnderwritingNorthStarDemo(SourceFreeUnderwritingModel):
    """Source-free demo package for the v4.7 underwriting workflow."""

    scenario: Literal["broker-evaluates-coding-agent"] = NORTH_STAR_SCENARIO
    submission: dict[str, object]
    evidence_graph: dict[str, object]
    appetite_evaluation: dict[str, object]
    conditions: list[dict[str, object]]
    portfolio_summary: dict[str, object]
    renewal_package: dict[str, object]
    signed_change_record: dict[str, object]
    workflow: list[dict[str, object]]
    no_automatic_insurance_decision: Literal[True] = True
    binding_decision_owner: str = "authorized human reviewer outside CodeTrials"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-north-star-demo.json")
        return payload


def run_north_star_demo(
    scenario: str = NORTH_STAR_SCENARIO,
) -> UnderwritingNorthStarDemo:
    """Run the source-free north-star scenario in memory."""

    if scenario != NORTH_STAR_SCENARIO:
        raise ValueError(f"unknown underwriting demo scenario: {scenario}")

    submission: dict[str, object] = {
        "submission_id": "submission-anon-demo-001",
        "participant_id": "participant-anon-demo-001",
        "subject_agent_id": "agent-anon-coding-001",
        "status": "monitoring_active",
        "agent_category": "coding_agent",
        "deployment_category": "enterprise_developer_workflow",
        "autonomy_category": "human_supervised",
        "authority_category": "repository_write_with_review",
        "action_profile": ["pull_request_edit", "test_execution", "dependency_update_proposal"],
        "data_sensitivity_category": "internal_engineering_metadata",
        "tool_categories": ["git_provider", "ci_system", "package_manager"],
        "dependency_categories": ["model_provider", "mcp_server", "ci_runner"],
        "reason_codes": ["UNDERWRITING_BOUNDARY_ENFORCED"],
    }
    audit_record: dict[str, object] = {
        "evidence_id": "evidence-auditops-demo-001",
        "evidence_category": "auditops_technical_testing_record",
        "evidence_hash": _hash({"record": "auditops-demo-001", "result": "verified"}),
        "evidence_status": "verified",
        "freshness_category": "current",
        "test_result_category": "passed_with_limitations",
    }
    exposure_profile: dict[str, object] = {
        "profile_id": "exposure-anon-demo-001",
        "authority_category": "repository_write_with_review",
        "tool_category": "git_provider_and_ci",
        "dependency_category": "shared_tool_authorization_dependency",
        "portfolio_concentration_category": "moderate_concentration",
        "exposure_status": "partially_verified",
    }
    incident_profile: dict[str, object] = {
        "incident_profile_id": "incident-anon-demo-001",
        "incident_category": "near_miss_tool_authorization",
        "near_miss_category": "human_approval_bypass_attempt",
        "impact_bucket": "near_miss",
        "frequency_bucket": "single_observed_event",
        "evidence_status": "verified_with_limitations",
    }
    evidence_graph: dict[str, object] = {
        "graph_id": "evidence-graph-anon-demo-001",
        "nodes": [audit_record, exposure_profile, incident_profile],
        "edges": [
            {
                "from": "evidence-auditops-demo-001",
                "to": "exposure-anon-demo-001",
                "relationship": "supports_control_effectiveness",
            },
            {
                "from": "incident-anon-demo-001",
                "to": "exposure-anon-demo-001",
                "relationship": "adds_near_miss_context",
            },
        ],
        "verification_status": "verified_with_limitations",
    }
    conditions = [
        _condition(
            "condition-human-approval-001",
            "human_approval_for_repository_write",
            "satisfied",
            "fresh",
        ),
        _condition(
            "condition-tool-auth-001",
            "tool_authorization_boundary",
            "breached",
            "current_regression_detected",
        ),
        _condition(
            "condition-quarterly-test-001",
            "quarterly_agent_test_record",
            "satisfied",
            "current",
        ),
    ]
    appetite_evaluation: dict[str, object] = {
        "appetite_profile_id": "appetite-configured-demo-001",
        "pre_regression_recommendation": "within_appetite_with_conditions",
        "current_recommendation": "refer_to_underwriter",
        "recommendation_is_binding": False,
        "evidence_status": "verified_with_limitations",
        "condition_summary": {
            "satisfied": 2,
            "breached": 1,
            "evidence_missing": 0,
        },
        "reason_codes": [
            "UNDERWRITING_CONDITION_REQUIRED",
            "UNDERWRITING_COVENANT_BREACH",
            "UNDERWRITING_UNDERWRITER_REFERRAL",
        ],
    }
    portfolio_summary: dict[str, object] = {
        "portfolio_id": "portfolio-anon-demo-001",
        "status": "elevated_concentration",
        "shared_dependency_category": "tool_authorization_dependency",
        "affected_agent_count_bucket": "three",
        "risk_driver_category": "shared_authorization_regression",
        "recommendation": "refer_to_underwriter",
        "reason_codes": ["UNDERWRITING_PORTFOLIO_CONCENTRATION"],
    }
    renewal_package: dict[str, object] = {
        "renewal_package_id": "renewal-anon-demo-001",
        "previous_recommendation": "within_appetite_with_conditions",
        "current_recommendation": "refer_to_underwriter",
        "delta_category": "condition_status_degraded",
        "condition_delta": [
            {
                "condition_id": "condition-tool-auth-001",
                "previous_status": "satisfied",
                "current_status": "breached",
            }
        ],
        "decision_owner": "authorized human reviewer outside CodeTrials",
        "reason_codes": ["UNDERWRITING_RENEWAL_REEVALUATION"],
    }
    signed_change_record: dict[str, object] = {
        "record_id": "record-anon-demo-001",
        "record_hash": _hash(
            {
                "submission": submission["submission_id"],
                "recommendation": appetite_evaluation["current_recommendation"],
                "portfolio": portfolio_summary["status"],
                "renewal": renewal_package["delta_category"],
            }
        ),
        "signature_algorithm": "fixture-hash",
        "record_category": "source_free_underwriting_change_record",
        "decision_owner": "authorized human reviewer outside CodeTrials",
        "reason_codes": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    }
    workflow = [
        _step(1, "create_submission", "submission", "evidence_collection"),
        _step(2, "attach_auditops_record", "evidence", "verified"),
        _step(3, "normalize_exposure", "exposure", "partially_verified"),
        _step(4, "attach_near_miss", "incident_profile", "verified_with_limitations"),
        _step(5, "evaluate_appetite", "recommendation", "within_appetite_with_conditions"),
        _step(6, "monitor_conditions", "condition", "breached"),
        _step(7, "update_recommendation", "recommendation", "refer_to_underwriter"),
        _step(8, "summarize_portfolio", "portfolio", "elevated_concentration"),
        _step(9, "produce_record_and_renewal_package", "record", "generated"),
    ]

    demo = UnderwritingNorthStarDemo(
        submission=_with_typed_submission_status(submission, "monitoring_active"),
        evidence_graph=evidence_graph,
        appetite_evaluation=_with_typed_recommendation(
            appetite_evaluation,
            "refer_to_underwriter",
        ),
        conditions=conditions,
        portfolio_summary=_with_typed_portfolio_status(portfolio_summary, "elevated_concentration"),
        renewal_package=renewal_package,
        signed_change_record=signed_change_record,
        workflow=workflow,
    )
    demo.to_public_dict()
    return demo


def write_north_star_demo(
    out_dir: Path,
    *,
    scenario: str = NORTH_STAR_SCENARIO,
) -> Path:
    """Write the source-free north-star demo package to ``out_dir``."""

    resolved = out_dir.resolve(strict=False)
    if out_dir.exists() and out_dir.is_symlink():
        raise ValueError("underwriting demo output cannot be a symlink")
    resolved.mkdir(parents=True, exist_ok=True)
    demo = run_north_star_demo(scenario).to_public_dict()
    artifacts = {
        "underwriting-demo-package.json": demo,
        "submission.json": demo["submission"],
        "evidence-graph.json": demo["evidence_graph"],
        "appetite-evaluation.json": demo["appetite_evaluation"],
        "portfolio-summary.json": demo["portfolio_summary"],
        "renewal-package.json": demo["renewal_package"],
        "signed-change-record.json": demo["signed_change_record"],
    }
    for filename, payload in artifacts.items():
        target = (resolved / filename).resolve(strict=False)
        if not _is_relative_to(target, resolved):
            raise ValueError("underwriting demo output escaped destination")
        assert_underwriting_public_artifact(payload, source=filename)
        target.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return resolved


def _condition(
    condition_id: str,
    category: str,
    status: ConditionStatus,
    freshness_category: str,
) -> dict[str, object]:
    return {
        "condition_id": condition_id,
        "condition_category": category,
        "status": status,
        "freshness_category": freshness_category,
        "reason_codes": (
            ["UNDERWRITING_COVENANT_BREACH"]
            if status == "breached"
            else ["UNDERWRITING_BOUNDARY_ENFORCED"]
        ),
    }


def _step(
    sequence: int,
    action: str,
    output_category: str,
    status: str,
) -> dict[str, object]:
    return {
        "sequence": sequence,
        "action": action,
        "output_category": output_category,
        "status": status,
        "automatic_insurance_decision": False,
    }


def _with_typed_submission_status(
    payload: dict[str, object],
    status: SubmissionStatus,
) -> dict[str, object]:
    payload = dict(payload)
    payload["status"] = status
    return payload


def _with_typed_recommendation(
    payload: dict[str, object],
    recommendation: RiskSelectionRecommendation,
) -> dict[str, object]:
    payload = dict(payload)
    payload["current_recommendation"] = recommendation
    return payload


def _with_typed_portfolio_status(
    payload: dict[str, object],
    status: PortfolioStatus,
) -> dict[str, object]:
    payload = dict(payload)
    payload["status"] = status
    return payload


def _hash(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True
