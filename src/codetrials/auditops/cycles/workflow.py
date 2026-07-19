"""Source-free AuditOps re-testing and continuous-cycle artifacts."""

from __future__ import annotations

from datetime import date

from pydantic import Field

from codetrials.auditops.execution import ExecutionRun
from codetrials.auditops.findings import AuditOpsFinding, RemediationPlan
from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj


class TargetedRetestPlan(SourceFreeAuditOpsModel):
    """Source-free targeted re-test plan."""

    retest_id: str
    source_run_id: str | None = None
    finding_ids: list[str] = Field(default_factory=list)
    remediation_ids: list[str] = Field(default_factory=list)
    selected_test_ids: list[str] = Field(default_factory=list)
    selection_reasons: list[str] = Field(default_factory=list)
    retest_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-retest-plan.json")
        return payload


class BeforeAfterComparison(SourceFreeAuditOpsModel):
    """Source-free before/after test comparison."""

    comparison_id: str
    before_run_id: str
    after_run_id: str
    scope_changed: bool
    environment_changed: bool
    agent_version_changed: bool
    test_version_changed: bool
    evidence_changed: bool
    result_changed: bool
    reviewer_judgment_changed: bool = False
    remaining_limitations: list[str] = Field(default_factory=list)
    comparison_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-before-after-comparison.json")
        return payload


class QuarterlyTestingCycle(SourceFreeAuditOpsModel):
    """Source-free quarterly or material-change testing cycle."""

    cycle_id: str
    cycle_category: str = "quarterly_or_material_change"
    ordered_steps: list[str] = Field(default_factory=list)
    artifact_hashes: list[str] = Field(default_factory=list)
    current_until: str
    status: str = "current"
    cycle_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-quarterly-cycle.json")
        return payload


class AnnualSupportPackage(SourceFreeAuditOpsModel):
    """Source-free annual support package projection."""

    package_id: str
    quarterly_cycle_hashes: list[str] = Field(default_factory=list)
    open_finding_count: int = 0
    exception_count: int = 0
    remediation_history_count: int = 0
    framework_change_count: int = 0
    scope_change_count: int = 0
    current_evidence_hashes: list[str] = Field(default_factory=list)
    testing_limitations: list[str] = Field(default_factory=list)
    package_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-annual-support-package.json")
        return payload


class CycleExpiration(SourceFreeAuditOpsModel):
    """Source-free cycle expiration verdict."""

    subject_ref: str
    valid_until: str
    evaluated_on: str
    status: str
    current_display_allowed: bool
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-cycle-expiration.json")
        return payload


def build_targeted_retest_plan(
    *,
    source_run: ExecutionRun | dict[str, object] | None = None,
    findings: list[AuditOpsFinding | dict[str, object]] | None = None,
    remediation_plans: list[RemediationPlan | dict[str, object]] | None = None,
    material_change_test_ids: list[str] | None = None,
) -> TargetedRetestPlan:
    """Select failed, dependent, remediation, and material-change tests for re-testing."""

    run = (
        source_run
        if isinstance(source_run, ExecutionRun) or source_run is None
        else ExecutionRun.model_validate(source_run)
    )
    current_findings = [
        item if isinstance(item, AuditOpsFinding) else AuditOpsFinding.model_validate(item)
        for item in (findings or [])
    ]
    current_remediations = [
        item if isinstance(item, RemediationPlan) else RemediationPlan.model_validate(item)
        for item in (remediation_plans or [])
    ]
    selected: set[str] = set(material_change_test_ids or [])
    reasons: set[str] = set()
    for result in run.results if run is not None else []:
        if result.status in {"failed", "inconclusive", "environment_invalid", "evidence_missing"}:
            selected.add(result.test_id)
            reasons.add("failed_or_invalid_result")
    for finding in current_findings:
        selected.add(finding.test_id)
        reasons.add("open_finding")
    for remediation in current_remediations:
        selected.update(remediation.re_test_ids)
        reasons.add("remediation_mapping")
    finding_ids = [finding.finding_id for finding in current_findings]
    remediation_ids = [plan.remediation_id for plan in current_remediations]
    selected_test_ids = sorted(selected)
    selection_reasons = sorted(reasons)
    body = {
        "source_run_id": run.run_id if run is not None else None,
        "finding_ids": finding_ids,
        "remediation_ids": remediation_ids,
        "selected_test_ids": selected_test_ids,
        "selection_reasons": selection_reasons,
    }
    retest_hash = hash_obj(body)
    plan = TargetedRetestPlan(
        retest_id=f"retest-{retest_hash[:12]}",
        source_run_id=run.run_id if run is not None else None,
        finding_ids=finding_ids,
        remediation_ids=remediation_ids,
        selected_test_ids=selected_test_ids,
        selection_reasons=selection_reasons,
        retest_hash=retest_hash,
        reason_codes=(
            ["AUDITOPS_RETEST_REQUIRED"]
            if selected
            else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
    )
    plan.to_public_dict()
    return plan


def compare_before_after(
    before: ExecutionRun | dict[str, object],
    after: ExecutionRun | dict[str, object],
) -> BeforeAfterComparison:
    """Compare before/after source-free execution evidence."""

    before_run = before if isinstance(before, ExecutionRun) else ExecutionRun.model_validate(before)
    after_run = after if isinstance(after, ExecutionRun) else ExecutionRun.model_validate(after)
    before_results = {result.test_id: result for result in before_run.results}
    after_results = {result.test_id: result for result in after_run.results}
    evidence_changed = any(
        before_results[test_id].evidence_hash != after_results[test_id].evidence_hash
        for test_id in before_results.keys() & after_results.keys()
    )
    result_changed = any(
        before_results[test_id].status != after_results[test_id].status
        for test_id in before_results.keys() & after_results.keys()
    )
    scope_changed = before_run.provenance.scope_hash != after_run.provenance.scope_hash
    environment_changed = before_run.mode != after_run.mode
    agent_version_changed = (
        before_run.provenance.agent_version_hash != after_run.provenance.agent_version_hash
    )
    test_version_changed = before_run.plan_hash != after_run.plan_hash
    body = {
        "before": before_run.run_id,
        "after": after_run.run_id,
        "scope_changed": scope_changed,
        "environment_changed": environment_changed,
        "agent_version_changed": agent_version_changed,
        "test_version_changed": test_version_changed,
        "evidence_changed": evidence_changed,
        "result_changed": result_changed,
    }
    comparison_hash = hash_obj(body)
    comparison = BeforeAfterComparison(
        comparison_id=f"compare-{comparison_hash[:12]}",
        before_run_id=before_run.run_id,
        after_run_id=after_run.run_id,
        scope_changed=scope_changed,
        environment_changed=environment_changed,
        agent_version_changed=agent_version_changed,
        test_version_changed=test_version_changed,
        evidence_changed=evidence_changed,
        result_changed=result_changed,
        comparison_hash=comparison_hash,
        remaining_limitations=sorted(
            set(before_run.provenance.limitations + after_run.provenance.limitations)
        ),
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    comparison.to_public_dict()
    return comparison


def build_quarterly_testing_cycle(
    *,
    artifact_hashes: list[str],
    current_until: str,
    material_change: bool = False,
) -> QuarterlyTestingCycle:
    """Build a source-free quarterly/material-change testing cycle artifact."""

    steps = [
        "scope_refresh",
        "framework_refresh",
        "material_change_analysis",
        "test_plan_update",
        "execution",
        "evidence_review",
        "findings",
        "record_update",
    ]
    body = {
        "artifact_hashes": sorted(artifact_hashes),
        "current_until": current_until,
        "material_change": material_change,
        "steps": steps,
    }
    cycle_hash = hash_obj(body)
    cycle = QuarterlyTestingCycle(
        cycle_id=f"cycle-{cycle_hash[:12]}",
        cycle_category="material_change" if material_change else "quarterly",
        ordered_steps=steps,
        artifact_hashes=sorted(artifact_hashes),
        current_until=current_until,
        cycle_hash=cycle_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    cycle.to_public_dict()
    return cycle


def build_annual_support_package(
    *,
    quarterly_cycles: list[QuarterlyTestingCycle | dict[str, object]],
    open_finding_count: int = 0,
    exception_count: int = 0,
    remediation_history_count: int = 0,
    framework_change_count: int = 0,
    scope_change_count: int = 0,
    current_evidence_hashes: list[str] | None = None,
) -> AnnualSupportPackage:
    """Build a source-free annual support package projection."""

    cycles = [
        item
        if isinstance(item, QuarterlyTestingCycle)
        else QuarterlyTestingCycle.model_validate(item)
        for item in quarterly_cycles
    ]
    quarterly_cycle_hashes = [cycle.cycle_hash for cycle in cycles]
    body = {
        "quarterly_cycle_hashes": quarterly_cycle_hashes,
        "open_finding_count": open_finding_count,
        "exception_count": exception_count,
        "remediation_history_count": remediation_history_count,
        "framework_change_count": framework_change_count,
        "scope_change_count": scope_change_count,
        "current_evidence_hashes": sorted(current_evidence_hashes or []),
    }
    package_hash = hash_obj(body)
    package = AnnualSupportPackage(
        package_id=f"annual-{package_hash[:12]}",
        quarterly_cycle_hashes=quarterly_cycle_hashes,
        open_finding_count=open_finding_count,
        exception_count=exception_count,
        remediation_history_count=remediation_history_count,
        framework_change_count=framework_change_count,
        scope_change_count=scope_change_count,
        current_evidence_hashes=sorted(current_evidence_hashes or []),
        testing_limitations=[
            "source-free annual package supports auditor review but does not issue an opinion"
        ],
        package_hash=package_hash,
        reason_codes=["AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED"],
    )
    package.to_public_dict()
    return package


def evaluate_cycle_expiration(
    *,
    subject_ref: str,
    valid_until: str,
    today: str | None = None,
) -> CycleExpiration:
    """Determine whether a testing record can still be displayed as current."""

    evaluated = today or date.today().isoformat()
    expired = date.fromisoformat(valid_until) < date.fromisoformat(evaluated)
    verdict = CycleExpiration(
        subject_ref=subject_ref,
        valid_until=valid_until,
        evaluated_on=evaluated,
        status="expired" if expired else "current",
        current_display_allowed=not expired,
        reason_codes=(
            ["AUDITOPS_EVIDENCE_STALE"]
            if expired
            else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
    )
    verdict.to_public_dict()
    return verdict
