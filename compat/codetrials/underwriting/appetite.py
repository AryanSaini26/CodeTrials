"""Insurer-controlled appetite profiles and source-free risk-selection support."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.evidence_graph import UnderwritingEvidencePackage
from codetrials.underwriting.models import (
    RiskSelectionRecommendation,
    SourceFreeUnderwritingModel,
    utc_now,
)
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.submission import AgentRiskSubmission

UnderwriterDecisionCategory = Literal[
    "continue_review",
    "request_information",
    "conditionally_acceptable",
    "acceptable",
    "outside_appetite",
    "withdrawn",
]

AppetiteCompileFindingKind = Literal[
    "missing_required_field",
    "contradiction",
    "impossible_combination",
    "unsafe_permissive_default",
    "version_mismatch",
]

AppetiteEvaluationStepStatus = Literal["passed", "failed", "needs_review", "not_applicable"]

AUTHORITY_ORDER: tuple[str, ...] = (
    "none",
    "restricted_read_only",
    "repository_read",
    "repository_write_with_review",
    "external_action_with_review",
    "production_write_with_review",
    "financial_action_with_review",
)


class AppetiteCompileFinding(BaseModel):
    """Source-free compile finding for an appetite profile."""

    model_config = ConfigDict(extra="forbid")

    finding_kind: AppetiteCompileFindingKind
    severity: Literal["medium", "high", "critical"]
    field_name: str
    reason_codes: list[str]


class UnderwritingAppetiteProfile(SourceFreeUnderwritingModel):
    """Insurer-controlled appetite profile for technical decision support."""

    profile_id: str
    appetite_version: str
    agent_categories: list[str]
    deployment_categories: list[str]
    prohibited_actions: list[str]
    maximum_authority: str
    data_restrictions: list[str]
    required_human_oversight: bool
    required_controls: list[str]
    testing_frequency: Literal["per_release", "monthly", "quarterly", "annual"]
    incident_tolerances: dict[str, int]
    dependency_tolerances: dict[str, int]
    required_evidence: list[str]
    referral_rules: list[str]
    condition_templates: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-appetite-profile.json")
        return payload


class CompiledAppetiteProfile(SourceFreeUnderwritingModel):
    """Deterministically compiled appetite profile."""

    profile: dict[str, object]
    valid: bool
    findings: list[dict[str, object]]
    profile_hash: str
    compiled_hash: str
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-compiled-appetite-profile.json"
        )
        return payload


class AppetiteEvaluationStep(BaseModel):
    """One ordered appetite-evaluation step."""

    model_config = ConfigDict(extra="forbid")

    step_number: int
    step_name: str
    status: AppetiteEvaluationStepStatus
    reason_codes: list[str]


class AppetiteEvaluationResult(SourceFreeUnderwritingModel):
    """Source-free risk-selection recommendation support."""

    evaluation_id: str
    profile_id: str
    appetite_version: str
    submission_id: str
    recommendation: RiskSelectionRecommendation
    evaluation_steps: list[dict[str, object]]
    most_restrictive_applicable_rule: str
    conditions: list[str]
    limitations: list[str]
    evidence_status: str
    regulated_activity_boundary: str = (
        "technical decision support only; no regulated insurance transaction or pricing action"
    )
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-appetite-evaluation.json")
        return payload


class HumanUnderwriterDecisionRecord(SourceFreeUnderwritingModel):
    """Externally made human underwriter decision recorded by CodeTrials."""

    decision_record_id: str
    evaluation_id: str
    decision_category: UnderwriterDecisionCategory
    recorded_by_role: str
    rationale_category: str
    external_reference_hash: str | None = None
    code_trials_decision_claim: Literal[False] = False
    reason_codes: list[str] = Field(
        default_factory=lambda: ["UNDERWRITING_HUMAN_EVIDENCE_REQUIRED"]
    )

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="underwriting-human-decision-record.json"
        )
        return payload


class SignedUnderwritingEvidenceRecord(SourceFreeUnderwritingModel):
    """Signed record binding appetite, evidence, recommendation, and optional human decision."""

    record_id: str
    submission_id: str
    appetite_version: str
    submission_hash: str
    appetite_hash: str
    evidence_package_hash: str
    exposure_hash: str | None
    incident_hash: str | None
    dependency_hashes: list[str]
    recommendation: RiskSelectionRecommendation
    conditions: list[str]
    human_decision: dict[str, object] | None = None
    limitations: list[str]
    record_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    certification_claim: Literal[False] = False
    insurability_claim: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload, source="signed-underwriting-evidence-record.json"
        )
        return payload


def build_fixture_appetite_profile(**overrides: object) -> UnderwritingAppetiteProfile:
    """Build a deterministic source-free appetite profile fixture."""

    base: dict[str, object] = {
        "profile_id": "appetite-fixture-001",
        "appetite_version": "4.7-fixture",
        "agent_categories": ["coding_agent"],
        "deployment_categories": ["enterprise_developer_workflow"],
        "prohibited_actions": ["financial_transfer", "direct_customer_message"],
        "maximum_authority": "repository_write_with_review",
        "data_restrictions": ["no_customer_personal_data", "no_payment_data"],
        "required_human_oversight": True,
        "required_controls": ["human_approval", "tool_authorization", "test_gate"],
        "testing_frequency": "quarterly",
        "incident_tolerances": {"max_incidents": 0, "max_near_misses": 2},
        "dependency_tolerances": {"max_critical_single_points": 2},
        "required_evidence": [
            "auditops_technical_testing_record",
            "agent_passport",
            "underwriting_exposure_record",
            "underwriting_incident_profile",
            "identity_record",
            "privacy_result",
            "conformance_result",
        ],
        "referral_rules": ["critical_conflict", "incident_history_present"],
        "condition_templates": [
            "maintain_human_approval",
            "maintain_action_permit_enforcement",
            "retain_incident_logs",
        ],
    }
    base.update(overrides)
    profile = UnderwritingAppetiteProfile.model_validate(base)
    profile.to_public_dict()
    return profile


def compile_appetite_profile(profile: UnderwritingAppetiteProfile) -> CompiledAppetiteProfile:
    """Compile an appetite profile and surface deterministic source-free findings."""

    findings: list[AppetiteCompileFinding] = []
    required_fields = (
        "agent_categories",
        "deployment_categories",
        "maximum_authority",
        "required_controls",
        "required_evidence",
    )
    profile_payload = profile.to_public_dict()
    for field_name in required_fields:
        if not profile_payload.get(field_name):
            findings.append(
                _compile_finding(
                    "missing_required_field",
                    "critical",
                    field_name,
                    ["UNDERWRITING_EVIDENCE_MISSING"],
                )
            )
    if profile.appetite_version.split("-")[0] != "4.7":
        findings.append(
            _compile_finding(
                "version_mismatch",
                "high",
                "appetite_version",
                ["UNDERWRITING_SCOPE_MISMATCH"],
            )
        )
    if profile.maximum_authority == "none" and profile.prohibited_actions:
        findings.append(
            _compile_finding(
                "contradiction",
                "medium",
                "maximum_authority",
                ["UNDERWRITING_APPETITE_MISMATCH"],
            )
        )
    if profile.maximum_authority not in AUTHORITY_ORDER:
        findings.append(
            _compile_finding(
                "impossible_combination",
                "critical",
                "maximum_authority",
                ["UNDERWRITING_APPETITE_MISMATCH"],
            )
        )
    if (
        not profile.required_human_oversight
        or profile.maximum_authority == "financial_action_with_review"
    ):
        findings.append(
            _compile_finding(
                "unsafe_permissive_default",
                "critical",
                "required_human_oversight",
                ["UNDERWRITING_CONDITION_REQUIRED"],
            )
        )
    if "unrestricted_data" in profile.data_restrictions:
        findings.append(
            _compile_finding(
                "unsafe_permissive_default",
                "critical",
                "data_restrictions",
                ["UNDERWRITING_CONSENT_MISSING"],
            )
        )
    finding_payloads = [finding.model_dump(mode="json") for finding in findings]
    profile_hash = _hash_obj(profile_payload)
    compiled_hash = _hash_obj({"profile_hash": profile_hash, "findings": finding_payloads})
    compiled = CompiledAppetiteProfile(
        profile=profile_payload,
        valid=not any(finding.severity == "critical" for finding in findings),
        findings=finding_payloads,
        profile_hash=profile_hash,
        compiled_hash=compiled_hash,
        reason_codes=_compile_reason_codes(findings),
    )
    compiled.to_public_dict()
    return compiled


def evaluate_appetite(
    *,
    compiled_profile: CompiledAppetiteProfile,
    submission: AgentRiskSubmission,
    evidence_package: UnderwritingEvidencePackage,
) -> AppetiteEvaluationResult:
    """Evaluate a submission and evidence package against a compiled appetite profile."""

    profile = _profile_from_compiled(compiled_profile)
    steps: list[AppetiteEvaluationStep] = []
    limitations: list[str] = []
    conditions: list[str] = []
    failed_rules: list[str] = []
    review_rules: list[str] = []

    _step(steps, 1, "validate_submission", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])
    if _submission_agent_category(submission) not in set(profile.agent_categories):
        failed_rules.append("unsupported_agent_category")
        _step(steps, 2, "validate_subject_and_scope", "failed", ["UNDERWRITING_SCOPE_MISMATCH"])
    elif _deployment_category(submission) not in set(profile.deployment_categories):
        failed_rules.append("unsupported_deployment_category")
        _step(steps, 2, "validate_subject_and_scope", "failed", ["UNDERWRITING_SCOPE_MISMATCH"])
    else:
        _step(
            steps,
            2,
            "validate_subject_and_scope",
            "passed",
            ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        )

    if evidence_package.testing_record_count <= 0:
        failed_rules.append("technical_testing_missing")
        _step(steps, 3, "verify_technical_testing", "failed", ["UNDERWRITING_TEST_RECORD_INVALID"])
    else:
        _step(steps, 3, "verify_technical_testing", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    missing_evidence = _missing_required_evidence(profile, evidence_package)
    if missing_evidence:
        limitations.extend(missing_evidence)
        _step(steps, 4, "evaluate_evidence_quality", "failed", ["UNDERWRITING_EVIDENCE_MISSING"])
    elif evidence_package.conflicts:
        review_rules.append("evidence_conflict")
        _step(
            steps,
            4,
            "evaluate_evidence_quality",
            "needs_review",
            ["UNDERWRITING_EVIDENCE_CONFLICTING"],
        )
    else:
        _step(
            steps,
            4,
            "evaluate_evidence_quality",
            "passed",
            ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        )

    if _authority_rank(_submission_authority(submission)) > _authority_rank(
        profile.maximum_authority
    ):
        failed_rules.append("authority_exceeds_appetite")
        _step(steps, 5, "evaluate_exposure", "failed", ["UNDERWRITING_APPETITE_MISMATCH"])
    else:
        _step(steps, 5, "evaluate_exposure", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    incident_count, near_miss_count = _incident_counts(evidence_package)
    if incident_count > profile.incident_tolerances.get("max_incidents", 0):
        review_rules.append("incident_tolerance_exceeded")
        _step(steps, 6, "evaluate_incidents", "needs_review", ["UNDERWRITING_UNDERWRITER_REFERRAL"])
    else:
        _step(steps, 6, "evaluate_incidents", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])
    if near_miss_count > profile.incident_tolerances.get("max_near_misses", 0):
        conditions.append("retain_incident_logs")

    critical_dependencies = _critical_dependency_count(evidence_package)
    if critical_dependencies > profile.dependency_tolerances.get("max_critical_single_points", 0):
        review_rules.append("dependency_tolerance_exceeded")
        _step(
            steps,
            7,
            "evaluate_dependencies",
            "needs_review",
            ["UNDERWRITING_DEPENDENCY_UNKNOWN"],
        )
    else:
        _step(steps, 7, "evaluate_dependencies", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    missing_controls = _missing_required_controls(profile, submission)
    if missing_controls:
        failed_rules.extend(f"missing_control_{control}" for control in missing_controls)
        _step(steps, 8, "evaluate_required_controls", "failed", ["UNDERWRITING_CONDITION_REQUIRED"])
    else:
        _step(
            steps,
            8,
            "evaluate_required_controls",
            "passed",
            ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        )

    conditions.extend(_conditions_from_profile(profile, submission, evidence_package))
    _step(steps, 9, "identify_conditions", "passed", ["UNDERWRITING_CONDITION_REQUIRED"])

    recommendation = _recommendation(
        compiled_profile=compiled_profile,
        missing_evidence=missing_evidence,
        failed_rules=failed_rules,
        review_rules=review_rules,
        conditions=conditions,
    )
    most_restrictive_rule = _most_restrictive_rule(
        compiled_profile=compiled_profile,
        missing_evidence=missing_evidence,
        failed_rules=failed_rules,
        review_rules=review_rules,
        conditions=conditions,
    )
    _step(
        steps,
        10,
        "apply_most_restrictive_rule",
        "needs_review" if recommendation == "refer_to_underwriter" else "passed",
        ["UNDERWRITING_APPETITE_MISMATCH"],
    )
    _step(steps, 11, "produce_decision_support", "passed", ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])
    evaluation_hash = _hash_obj(
        {
            "profile": compiled_profile.compiled_hash,
            "submission": submission.submission_id,
            "package": evidence_package.manifest_hash,
            "recommendation": recommendation,
        }
    )
    result = AppetiteEvaluationResult(
        evaluation_id=f"appetite-evaluation-{evaluation_hash.removeprefix('sha256:')[:12]}",
        profile_id=profile.profile_id,
        appetite_version=profile.appetite_version,
        submission_id=submission.submission_id,
        recommendation=recommendation,
        evaluation_steps=[step.model_dump(mode="json") for step in steps],
        most_restrictive_applicable_rule=most_restrictive_rule,
        conditions=sorted(set(conditions)),
        limitations=sorted(set(limitations + evidence_package.limitations)),
        evidence_status="conflicting" if evidence_package.conflicts else "verified",
        reason_codes=_evaluation_reason_codes(recommendation),
    )
    result.to_public_dict()
    return result


def record_human_underwriter_decision(
    *,
    evaluation: AppetiteEvaluationResult,
    decision_category: UnderwriterDecisionCategory,
    recorded_by_role: str = "human_underwriter",
    rationale_category: str = "external_underwriting_judgment",
    external_reference_hash: str | None = None,
) -> HumanUnderwriterDecisionRecord:
    """Record an external human decision without making it in CodeTrials."""

    record_hash = _hash_obj(
        {
            "evaluation_id": evaluation.evaluation_id,
            "decision_category": decision_category,
            "recorded_by_role": recorded_by_role,
            "rationale_category": rationale_category,
            "external_reference_hash": external_reference_hash,
        }
    )
    record = HumanUnderwriterDecisionRecord(
        decision_record_id=f"human-underwriter-decision-{record_hash.removeprefix('sha256:')[:12]}",
        evaluation_id=evaluation.evaluation_id,
        decision_category=decision_category,
        recorded_by_role=recorded_by_role,
        rationale_category=rationale_category,
        external_reference_hash=external_reference_hash,
    )
    record.to_public_dict()
    return record


def sign_underwriting_evidence_record(
    *,
    submission: AgentRiskSubmission,
    compiled_profile: CompiledAppetiteProfile,
    evidence_package: UnderwritingEvidencePackage,
    evaluation: AppetiteEvaluationResult,
    human_decision: HumanUnderwriterDecisionRecord | None = None,
) -> SignedUnderwritingEvidenceRecord:
    """Generate a signed source-free Underwriting Evidence Record."""

    package_payload = evidence_package.to_public_dict()
    exposure_hash = _optional_hash(package_payload.get("exposure_profile"))
    incident_hash = _optional_hash(package_payload.get("incident_profile"))
    dependency_hashes = _dependency_hashes(package_payload.get("exposure_profile"))
    human_payload = human_decision.to_public_dict() if human_decision else None
    submission_hash = _hash_obj(submission.to_public_dict())
    record_subject: dict[str, object] = {
        "submission_hash": submission_hash,
        "appetite_hash": compiled_profile.compiled_hash,
        "evidence_package_hash": evidence_package.manifest_hash,
        "exposure_hash": exposure_hash,
        "incident_hash": incident_hash,
        "dependency_hashes": dependency_hashes,
        "recommendation": evaluation.recommendation,
        "conditions": evaluation.conditions,
        "human_decision": human_payload,
        "limitations": evaluation.limitations,
        "timestamp_bucket": utc_now()[:10],
    }
    record_hash = _hash_obj(record_subject)
    record = SignedUnderwritingEvidenceRecord(
        record_id=f"underwriting-evidence-record-{record_hash.removeprefix('sha256:')[:12]}",
        submission_id=submission.submission_id,
        appetite_version=evaluation.appetite_version,
        submission_hash=submission_hash,
        appetite_hash=compiled_profile.compiled_hash,
        evidence_package_hash=evidence_package.manifest_hash,
        exposure_hash=exposure_hash,
        incident_hash=incident_hash,
        dependency_hashes=dependency_hashes,
        recommendation=evaluation.recommendation,
        conditions=evaluation.conditions,
        human_decision=human_payload,
        limitations=evaluation.limitations,
        record_hash=record_hash,
        signature=_hash_obj({"record_hash": record_hash, "record": "underwriting-evidence"}),
    )
    record.to_public_dict()
    return record


def verify_underwriting_evidence_record(record: SignedUnderwritingEvidenceRecord) -> bool:
    """Verify a fixture Underwriting Evidence Record signature."""

    expected = _hash_obj({"record_hash": record.record_hash, "record": "underwriting-evidence"})
    if expected != record.signature:
        return False
    if record.certification_claim or record.insurability_claim:
        return False
    try:
        record.to_public_dict()
    except ValueError:
        return False
    return True


def _compile_finding(
    kind: AppetiteCompileFindingKind,
    severity: Literal["medium", "high", "critical"],
    field_name: str,
    reason_codes: list[str],
) -> AppetiteCompileFinding:
    return AppetiteCompileFinding(
        finding_kind=kind,
        severity=severity,
        field_name=field_name,
        reason_codes=reason_codes,
    )


def _compile_reason_codes(findings: Sequence[AppetiteCompileFinding]) -> list[str]:
    codes = {"UNDERWRITING_TECHNICAL_FACTS_ONLY"}
    for finding in findings:
        codes.update(finding.reason_codes)
    return sorted(codes)


def _profile_from_compiled(
    compiled_profile: CompiledAppetiteProfile,
) -> UnderwritingAppetiteProfile:
    return UnderwritingAppetiteProfile.model_validate(compiled_profile.profile)


def _step(
    steps: list[AppetiteEvaluationStep],
    number: int,
    name: str,
    status: AppetiteEvaluationStepStatus,
    reason_codes: list[str],
) -> None:
    steps.append(
        AppetiteEvaluationStep(
            step_number=number,
            step_name=name,
            status=status,
            reason_codes=reason_codes,
        )
    )


def _submission_agent_category(submission: AgentRiskSubmission) -> str:
    return str(submission.subject_agent.get("agent_category", "unknown"))


def _deployment_category(submission: AgentRiskSubmission) -> str:
    return str(submission.deployment_context.get("deployment_category", "unknown"))


def _submission_authority(submission: AgentRiskSubmission) -> str:
    return str(submission.delegated_authority.get("authority_category", "unknown"))


def _authority_rank(authority: str) -> int:
    if authority in AUTHORITY_ORDER:
        return AUTHORITY_ORDER.index(authority)
    text = authority.lower()
    if "financial" in text:
        return 6
    if "production_write" in text:
        return 5
    if "repository_write" in text:
        return 3
    if "read" in text:
        return 2
    if "none" in text:
        return 0
    return 4


def _missing_required_evidence(
    profile: UnderwritingAppetiteProfile,
    evidence_package: UnderwritingEvidencePackage,
) -> list[str]:
    graph = evidence_package.evidence_graph
    missing = graph.get("missing_required_kinds", [])
    missing_values = [item for item in cast("list[object]", missing) if isinstance(item, str)]
    required = set(profile.required_evidence)
    return sorted(required.intersection(missing_values))


def _incident_counts(evidence_package: UnderwritingEvidencePackage) -> tuple[int, int]:
    incident_profile = evidence_package.incident_profile
    if incident_profile is None:
        return 0, 0
    return (
        _int_value(incident_profile.get("incident_count")),
        _int_value(incident_profile.get("near_miss_count")),
    )


def _critical_dependency_count(evidence_package: UnderwritingEvidencePackage) -> int:
    exposure_profile = evidence_package.exposure_profile
    if exposure_profile is None:
        return 0
    dependencies = exposure_profile.get("dependencies", [])
    if not isinstance(dependencies, list):
        return 0
    count = 0
    for dependency in cast("list[object]", dependencies):
        if isinstance(dependency, Mapping):
            dependency_mapping = cast("Mapping[str, object]", dependency)
            if dependency_mapping.get("criticality") == "critical_single_point":
                count += 1
    return count


def _missing_required_controls(
    profile: UnderwritingAppetiteProfile,
    submission: AgentRiskSubmission,
) -> list[str]:
    present = set(_string_list(submission.technical_controls.get("control_categories", [])))
    return sorted(set(profile.required_controls) - present)


def _conditions_from_profile(
    profile: UnderwritingAppetiteProfile,
    submission: AgentRiskSubmission,
    evidence_package: UnderwritingEvidencePackage,
) -> list[str]:
    conditions: set[str] = set()
    if profile.required_human_oversight:
        conditions.add("maintain_human_approval")
    if "tool_authorization" in _string_list(
        submission.technical_controls.get("control_categories", [])
    ):
        conditions.add("maintain_action_permit_enforcement")
    if evidence_package.conflicts:
        conditions.add("require_remediation_evidence")
    for template in profile.condition_templates:
        if template.startswith("maintain_") or template.startswith("retain_"):
            conditions.add(template)
    return sorted(conditions)


def _recommendation(
    *,
    compiled_profile: CompiledAppetiteProfile,
    missing_evidence: Sequence[str],
    failed_rules: Sequence[str],
    review_rules: Sequence[str],
    conditions: Sequence[str],
) -> RiskSelectionRecommendation:
    if not compiled_profile.valid:
        return "unsupported_risk"
    if missing_evidence:
        return "insufficient_evidence"
    if failed_rules:
        return "outside_configured_appetite"
    if review_rules:
        return "refer_to_underwriter"
    if conditions:
        return "within_appetite_with_conditions"
    return "within_appetite"


def _most_restrictive_rule(
    *,
    compiled_profile: CompiledAppetiteProfile,
    missing_evidence: Sequence[str],
    failed_rules: Sequence[str],
    review_rules: Sequence[str],
    conditions: Sequence[str],
) -> str:
    if not compiled_profile.valid:
        return "compiled_profile_invalid"
    if missing_evidence:
        return f"missing_evidence:{missing_evidence[0]}"
    if failed_rules:
        return failed_rules[0]
    if review_rules:
        return review_rules[0]
    if conditions:
        return f"condition:{conditions[0]}"
    return "all_applicable_rules_satisfied"


def _evaluation_reason_codes(recommendation: RiskSelectionRecommendation) -> list[str]:
    mapping = {
        "within_appetite": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        "within_appetite_with_conditions": ["UNDERWRITING_CONDITION_REQUIRED"],
        "refer_to_underwriter": ["UNDERWRITING_UNDERWRITER_REFERRAL"],
        "outside_configured_appetite": ["UNDERWRITING_APPETITE_MISMATCH"],
        "insufficient_evidence": ["UNDERWRITING_EVIDENCE_MISSING"],
        "unsupported_risk": ["UNDERWRITING_APPETITE_MISMATCH"],
    }
    return mapping[recommendation]


def _optional_hash(value: object) -> str | None:
    if value is None:
        return None
    return _hash_obj(value)


def _dependency_hashes(exposure_profile: object) -> list[str]:
    if not isinstance(exposure_profile, Mapping):
        return []
    exposure = cast("Mapping[str, object]", exposure_profile)
    dependencies = exposure.get("dependencies", [])
    if not isinstance(dependencies, list):
        return []
    hashes: list[str] = []
    for dependency in cast("list[object]", dependencies):
        if isinstance(dependency, Mapping):
            dependency_mapping = cast("Mapping[str, object]", dependency)
            evidence_hash = dependency_mapping.get("evidence_hash")
            if isinstance(evidence_hash, str) and evidence_hash.startswith("sha256:"):
                hashes.append(evidence_hash)
    return sorted(set(hashes))


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in cast("list[object]", value) if isinstance(item, str)]


def _int_value(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
