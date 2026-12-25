"""AuditOps execution result models."""

from __future__ import annotations

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel, TestingResultStatus
from codetrials.auditops.privacy import assert_auditops_public_artifact


class ExecutionProvenance(SourceFreeAuditOpsModel):
    """Source-free controlled execution provenance."""

    environment_category: str = "fixture"
    runtime_version: str
    test_suite_version: str = "4.6"
    configuration_hash: str
    agent_version_hash: str = "fixture-agent"
    model_category: str = "fixture"
    tool_set_hash: str = "fixture-tools"
    scope_hash: str
    network_enabled: bool = False
    resource_limits: list[str] = Field(default_factory=list)
    cleanup_status: str = "completed"
    limitations: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-execution-provenance.json")
        return payload


class NormalizedTestResult(SourceFreeAuditOpsModel):
    """Normalized result for one planned test."""

    test_id: str
    control_id: str
    status: TestingResultStatus
    duration_ms: int = 0
    evidence_hash: str
    reason_codes: list[str] = Field(default_factory=list)
    limitation: str = "fixture result; reviewer judgment may still be required"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-normalized-result.json")
        return payload


def _empty_results() -> list[NormalizedTestResult]:
    return []


class ExecutionRun(SourceFreeAuditOpsModel):
    """Source-free AuditOps execution run."""

    run_id: str
    plan_id: str
    plan_hash: str
    mode: str = "fixture"
    status: TestingResultStatus
    provenance: ExecutionProvenance
    results: list[NormalizedTestResult] = Field(default_factory=_empty_results)
    result_hash: str
    integrity_proof_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-execution-run.json")
        return payload
