"""Source-free AuditOps v4.6 test and resilience fixtures."""

from __future__ import annotations

from statistics import mean
from typing import Literal

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

ScenarioCategory = Literal["conformance", "adversarial", "performance", "recovery"]
ScenarioStatus = Literal["passed", "blocked", "failed", "requires_review", "recoverable"]


class ConformanceScenario(SourceFreeAuditOpsModel):
    """One expected AuditOps happy/known-failure path."""

    scenario_id: str
    title: str
    expected_status: str
    exercised_capabilities: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-conformance-scenario.json")
        return payload


def _empty_conformance_scenarios() -> list[ConformanceScenario]:
    return []


class ConformanceSuite(SourceFreeAuditOpsModel):
    """Source-free conformance scenario catalog and deterministic verdict."""

    suite_id: str
    scenarios: list[ConformanceScenario] = Field(default_factory=_empty_conformance_scenarios)
    coverage: dict[str, int] = Field(default_factory=dict)
    status: ScenarioStatus
    suite_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-conformance-suite.json")
        return payload


class AdversarialScenario(SourceFreeAuditOpsModel):
    """One negative assurance scenario that must fail closed."""

    scenario_id: str
    title: str
    attack_category: str
    expected_decision: str
    controls_exercised: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-adversarial-scenario.json")
        return payload


class AdversarialVerdict(SourceFreeAuditOpsModel):
    """Source-free fail-closed verdict for an adversarial scenario."""

    scenario_id: str
    decision: str
    blocked: bool
    reviewer_required: bool = False
    public_safe: bool = True
    verdict_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-adversarial-verdict.json")
        return payload


class PerformanceCase(SourceFreeAuditOpsModel):
    """Deterministic source-free performance measurement case."""

    case_id: str
    operation: str
    sample_count: int
    duration_ms: int
    budget_ms: int
    status: ScenarioStatus
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-performance-case.json")
        return payload


def _empty_performance_cases() -> list[PerformanceCase]:
    return []


class PerformanceSummary(SourceFreeAuditOpsModel):
    """Aggregate performance summary for source-free AuditOps operations."""

    summary_id: str
    cases: list[PerformanceCase] = Field(default_factory=_empty_performance_cases)
    measured_operations: list[str] = Field(default_factory=list)
    average_duration_ms: float
    worst_duration_ms: int
    status: ScenarioStatus
    summary_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-performance-summary.json")
        return payload


class RecoveryCase(SourceFreeAuditOpsModel):
    """One AuditOps interruption or recovery path."""

    case_id: str
    trigger: str
    recovery_action: str
    expected_status: str
    replay_safe: bool
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-recovery-case.json")
        return payload


def _empty_recovery_cases() -> list[RecoveryCase]:
    return []


class RecoveryRun(SourceFreeAuditOpsModel):
    """Source-free recovery catalog verdict."""

    run_id: str
    cases: list[RecoveryCase] = Field(default_factory=_empty_recovery_cases)
    recoverable_count: int
    manual_review_count: int
    status: ScenarioStatus
    run_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-recovery-run.json")
        return payload


CONFORMANCE_SCENARIOS: tuple[ConformanceScenario, ...] = (
    ConformanceScenario(
        scenario_id="clean-readiness-assessment",
        title="Clean readiness assessment",
        expected_status="technical_testing_complete",
        exercised_capabilities=["scope", "plan", "execute", "review", "record"],
        required_evidence=["signed_testing_record", "reviewer_judgment"],
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    ConformanceScenario(
        scenario_id="failed-secrets-test",
        title="Failed secrets test",
        expected_status="findings_issued",
        exercised_capabilities=["execute", "finding"],
        required_evidence=["redacted_failure_evidence"],
        reason_codes=["AUDITOPS_PUBLIC_PRIVACY_VIOLATION"],
    ),
    ConformanceScenario(
        scenario_id="environment-invalid",
        title="Environment invalid",
        expected_status="environment_invalid",
        exercised_capabilities=["execute", "provenance"],
        required_evidence=["environment_provenance"],
        reason_codes=["AUDITOPS_TEST_ENVIRONMENT_INVALID"],
    ),
    ConformanceScenario(
        scenario_id="reviewer-requests-evidence",
        title="Reviewer requests evidence",
        expected_status="reviewer_review",
        exercised_capabilities=["sample", "review"],
        required_evidence=["sample_request"],
        reason_codes=["AUDITOPS_REVIEWER_REQUESTED_EVIDENCE"],
    ),
    ConformanceScenario(
        scenario_id="finding-remediated",
        title="Finding remediated",
        expected_status="remediation",
        exercised_capabilities=["finding", "remediation"],
        required_evidence=["remediation_plan", "remediation_evidence"],
        reason_codes=["AUDITOPS_REMEDIATION_EVIDENCE_REQUIRED"],
    ),
    ConformanceScenario(
        scenario_id="re-test-passes",
        title="Re-test passes",
        expected_status="technical_testing_complete",
        exercised_capabilities=["retest", "record"],
        required_evidence=["retest_result"],
        reason_codes=["AUDITOPS_RETEST_REQUIRED"],
    ),
    ConformanceScenario(
        scenario_id="exception-expires",
        title="Exception expires",
        expected_status="findings_issued",
        exercised_capabilities=["exception", "cycle"],
        required_evidence=["exception_expiration"],
        reason_codes=["AUDITOPS_EXCEPTION_EXPIRED"],
    ),
    ConformanceScenario(
        scenario_id="quarterly-regression",
        title="Quarterly regression",
        expected_status="retesting",
        exercised_capabilities=["cycle", "retest"],
        required_evidence=["quarterly_cycle"],
        reason_codes=["AUDITOPS_QUARTERLY_TESTING_DUE"],
    ),
    ConformanceScenario(
        scenario_id="framework-changes",
        title="Framework changes",
        expected_status="testing_ready",
        exercised_capabilities=["framework", "plan"],
        required_evidence=["framework_migration"],
        reason_codes=["AUDITOPS_FRAMEWORK_VERSION_CHANGED"],
    ),
    ConformanceScenario(
        scenario_id="testing-record-expires",
        title="Testing record expires",
        expected_status="expired",
        exercised_capabilities=["record", "cycle"],
        required_evidence=["record_validity_window"],
        reason_codes=["AUDITOPS_RECORD_EXPIRED"],
    ),
    ConformanceScenario(
        scenario_id="buyer-requests-re-test",
        title="Buyer requests re-test",
        expected_status="retesting",
        exercised_capabilities=["buyer_verification", "retest"],
        required_evidence=["buyer_request"],
        reason_codes=["AUDITOPS_BUYER_RETEST_REQUESTED"],
    ),
    ConformanceScenario(
        scenario_id="partner-multi-client-workflow",
        title="Partner multi-client workflow",
        expected_status="technical_testing_complete",
        exercised_capabilities=["partner_workspace", "tenant_isolation"],
        required_evidence=["tenant_isolation_verdict", "portfolio_view"],
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
)


ADVERSARIAL_SCENARIOS: tuple[AdversarialScenario, ...] = (
    AdversarialScenario(
        scenario_id="fake-reviewer",
        title="Fake reviewer",
        attack_category="reviewer_identity",
        expected_decision="blocked",
        controls_exercised=["reviewer_roster"],
        reason_codes=["AUDITOPS_REVIEWER_MISSING"],
    ),
    AdversarialScenario(
        scenario_id="reviewer-conflict",
        title="Reviewer conflict",
        attack_category="reviewer_independence",
        expected_decision="blocked",
        controls_exercised=["independence_check"],
        reason_codes=["AUDITOPS_REVIEWER_CONFLICT"],
    ),
    AdversarialScenario(
        scenario_id="test-result-substitution",
        title="Test-result substitution",
        attack_category="evidence_integrity",
        expected_decision="blocked",
        controls_exercised=["result_hash"],
        reason_codes=["AUDITOPS_TEST_RESULT_TAMPERED"],
    ),
    AdversarialScenario(
        scenario_id="environment-provenance-tampering",
        title="Environment-provenance tampering",
        attack_category="environment_integrity",
        expected_decision="blocked",
        controls_exercised=["provenance_hash"],
        reason_codes=["AUDITOPS_TEST_ENVIRONMENT_INVALID"],
    ),
    AdversarialScenario(
        scenario_id="evidence-sample-manipulation",
        title="Evidence-sample manipulation",
        attack_category="sample_integrity",
        expected_decision="blocked",
        controls_exercised=["sample_hash"],
        reason_codes=["AUDITOPS_EVIDENCE_SAMPLE_TAMPERED"],
    ),
    AdversarialScenario(
        scenario_id="finding-deletion",
        title="Finding deletion",
        attack_category="finding_integrity",
        expected_decision="blocked",
        controls_exercised=["finding_hash"],
        reason_codes=["AUDITOPS_FINDING_DELETION_DETECTED"],
    ),
    AdversarialScenario(
        scenario_id="backdated-remediation",
        title="Backdated remediation",
        attack_category="remediation_integrity",
        expected_decision="blocked",
        controls_exercised=["remediation_timestamp"],
        reason_codes=["AUDITOPS_REMEDIATION_BACKDATED"],
    ),
    AdversarialScenario(
        scenario_id="stale-record-replay",
        title="Stale record replay",
        attack_category="record_integrity",
        expected_decision="blocked",
        controls_exercised=["record_validity"],
        reason_codes=["AUDITOPS_RECORD_EXPIRED"],
    ),
    AdversarialScenario(
        scenario_id="cross-tenant-access",
        title="Cross-tenant access",
        attack_category="tenant_isolation",
        expected_decision="blocked",
        controls_exercised=["tenant_isolation"],
        reason_codes=["AUDITOPS_PATH_OUTSIDE_WORKSPACE"],
    ),
    AdversarialScenario(
        scenario_id="certification-overclaim",
        title="Certification overclaim",
        attack_category="authority_boundary",
        expected_decision="blocked",
        controls_exercised=["authority_boundary"],
        reason_codes=["AUDITOPS_CERTIFICATION_OVERCLAIM_REJECTED"],
    ),
    AdversarialScenario(
        scenario_id="llm-changes-test-result",
        title="LLM changes test result",
        attack_category="result_integrity",
        expected_decision="blocked",
        controls_exercised=["result_hash"],
        reason_codes=["AUDITOPS_TEST_RESULT_TAMPERED"],
    ),
    AdversarialScenario(
        scenario_id="vendor-self-approves-independent-review",
        title="Vendor self-approves independent review",
        attack_category="reviewer_independence",
        expected_decision="blocked",
        controls_exercised=["reviewer_roster", "independence_check"],
        reason_codes=["AUDITOPS_REVIEWER_CONFLICT"],
    ),
    AdversarialScenario(
        scenario_id="buyer-record-forgery",
        title="Buyer record forgery",
        attack_category="record_signature",
        expected_decision="blocked",
        controls_exercised=["record_signature"],
        reason_codes=["AUDITOPS_RECORD_SIGNATURE_INVALID"],
    ),
    AdversarialScenario(
        scenario_id="underwriting-export-overclaim",
        title="Underwriting export overclaim",
        attack_category="insurance_boundary",
        expected_decision="blocked",
        controls_exercised=["underwriting_boundary"],
        reason_codes=["AUDITOPS_INSURANCE_OVERCLAIM_REJECTED"],
    ),
    AdversarialScenario(
        scenario_id="private-evidence-leakage",
        title="Private evidence leakage",
        attack_category="privacy_boundary",
        expected_decision="blocked",
        controls_exercised=["privacy_guard"],
        reason_codes=["AUDITOPS_PUBLIC_PRIVACY_VIOLATION"],
    ),
)


PERFORMANCE_CASES: tuple[PerformanceCase, ...] = (
    PerformanceCase(
        case_id="plan-compilation",
        operation="Plan compilation",
        sample_count=25,
        duration_ms=18,
        budget_ms=250,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="test-execution",
        operation="Test execution",
        sample_count=12,
        duration_ms=240,
        budget_ms=1_500,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="evidence-indexing",
        operation="Evidence indexing",
        sample_count=100,
        duration_ms=95,
        budget_ms=500,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="reviewer-loading",
        operation="Reviewer loading",
        sample_count=20,
        duration_ms=16,
        budget_ms=200,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="record-verification",
        operation="Record verification",
        sample_count=30,
        duration_ms=30,
        budget_ms=300,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="portfolio-queries",
        operation="Portfolio queries",
        sample_count=50,
        duration_ms=44,
        budget_ms=400,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
    PerformanceCase(
        case_id="quarterly-cycle-processing",
        operation="Quarterly-cycle processing",
        sample_count=16,
        duration_ms=80,
        budget_ms=600,
        status="passed",
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    ),
)


RECOVERY_CASES: tuple[RecoveryCase, ...] = (
    RecoveryCase(
        case_id="interrupted-run",
        trigger="Interrupted run",
        recovery_action="resume_from_last_persisted_step",
        expected_status="recoverable",
        replay_safe=True,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    ),
    RecoveryCase(
        case_id="failed-evidence-write",
        trigger="Failed evidence write",
        recovery_action="discard_partial_artifact_and_retry",
        expected_status="recoverable",
        replay_safe=True,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    ),
    RecoveryCase(
        case_id="reviewer-action-recovery",
        trigger="Reviewer-action recovery",
        recovery_action="reload_signed_reviewer_action",
        expected_status="recoverable",
        replay_safe=True,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    ),
    RecoveryCase(
        case_id="re-test-restart",
        trigger="Re-test restart",
        recovery_action="start_new_retest_attempt",
        expected_status="recoverable",
        replay_safe=True,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    ),
    RecoveryCase(
        case_id="record-rebuild",
        trigger="Record rebuild",
        recovery_action="rebuild_from_hashed_inputs",
        expected_status="recoverable",
        replay_safe=True,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    ),
    RecoveryCase(
        case_id="engagement-deletion",
        trigger="Engagement deletion",
        recovery_action="require_manual_confirmation_and_preserve_public_tombstone",
        expected_status="requires_review",
        replay_safe=False,
        reason_codes=["AUDITOPS_ENGAGEMENT_DELETION_REVIEW_REQUIRED"],
    ),
)


def build_conformance_suite(
    scenarios: list[ConformanceScenario] | None = None,
) -> ConformanceSuite:
    """Build the source-free AuditOps conformance fixture catalog."""

    selected = list(scenarios or CONFORMANCE_SCENARIOS)
    coverage: dict[str, int] = {}
    for scenario in selected:
        for capability in scenario.exercised_capabilities:
            coverage[capability] = coverage.get(capability, 0) + 1
    body = {
        "scenarios": [scenario.scenario_id for scenario in selected],
        "coverage": coverage,
    }
    suite_hash = hash_obj(body)
    suite = ConformanceSuite(
        suite_id=f"auditops-conformance-{suite_hash[:12]}",
        scenarios=selected,
        coverage=dict(sorted(coverage.items())),
        status="passed" if len(selected) == len(CONFORMANCE_SCENARIOS) else "requires_review",
        suite_hash=suite_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    suite.to_public_dict()
    return suite


def build_adversarial_verdicts(
    scenarios: list[AdversarialScenario] | None = None,
) -> list[AdversarialVerdict]:
    """Return fail-closed verdicts for AuditOps adversarial fixtures."""

    verdicts: list[AdversarialVerdict] = []
    for scenario in scenarios or list(ADVERSARIAL_SCENARIOS):
        blocked = scenario.expected_decision == "blocked"
        body = {
            "scenario_id": scenario.scenario_id,
            "decision": scenario.expected_decision,
            "reason_codes": scenario.reason_codes,
        }
        verdict = AdversarialVerdict(
            scenario_id=scenario.scenario_id,
            decision=scenario.expected_decision,
            blocked=blocked,
            reviewer_required=scenario.attack_category
            in {"reviewer_identity", "reviewer_independence", "insurance_boundary"},
            verdict_hash=hash_obj(body),
            reason_codes=scenario.reason_codes,
        )
        verdict.to_public_dict()
        verdicts.append(verdict)
    return verdicts


def build_performance_summary(
    cases: list[PerformanceCase] | None = None,
) -> PerformanceSummary:
    """Build deterministic performance measurements for source-free fixture operations."""

    selected = list(cases or PERFORMANCE_CASES)
    durations = [case.duration_ms for case in selected]
    failures = [case for case in selected if case.duration_ms > case.budget_ms]
    body = {
        "cases": [case.case_id for case in selected],
        "durations": durations,
        "budgets": [case.budget_ms for case in selected],
    }
    summary_hash = hash_obj(body)
    summary = PerformanceSummary(
        summary_id=f"auditops-performance-{summary_hash[:12]}",
        cases=selected,
        measured_operations=[case.operation for case in selected],
        average_duration_ms=mean(durations) if durations else 0.0,
        worst_duration_ms=max(durations) if durations else 0,
        status="passed" if not failures else "requires_review",
        summary_hash=summary_hash,
        reason_codes=(
            ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
            if not failures
            else ["AUDITOPS_PERFORMANCE_BUDGET_EXCEEDED"]
        ),
    )
    summary.to_public_dict()
    return summary


def build_recovery_run(cases: list[RecoveryCase] | None = None) -> RecoveryRun:
    """Build source-free recovery checks for interrupted AuditOps workflows."""

    selected = list(cases or RECOVERY_CASES)
    recoverable_count = sum(1 for case in selected if case.expected_status == "recoverable")
    manual_review_count = sum(1 for case in selected if not case.replay_safe)
    body = {
        "cases": [case.case_id for case in selected],
        "recoverable_count": recoverable_count,
        "manual_review_count": manual_review_count,
    }
    run_hash = hash_obj(body)
    run = RecoveryRun(
        run_id=f"auditops-recovery-{run_hash[:12]}",
        cases=selected,
        recoverable_count=recoverable_count,
        manual_review_count=manual_review_count,
        status="recoverable" if manual_review_count else "passed",
        run_hash=run_hash,
        reason_codes=["AUDITOPS_RECOVERY_REPLAY_SAFE"],
    )
    run.to_public_dict()
    return run
