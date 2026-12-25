"""Shared remediation workflow engine.

Orchestrates the full loop for one finding: verify exploitability, compile a constrained
plan, run a kernel-backed patch attempt, verify the patch against the safety gates, and
compute the risk delta. Per-category workflows wrap this with their own defaults, fixtures,
and reports. The result is public-safe.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.remediation.attempt import PatchAttempt, run_attempt
from codetrials.remediation.exploitability import ExploitabilityProof, verify_finding
from codetrials.remediation.model import Finding
from codetrials.remediation.patch_verify import VerificationReport, verify_patch
from codetrials.remediation.planner import RemediationPlan, compile_plan
from codetrials.remediation.risk_delta import RiskDelta, compute_risk_delta
from codetrials.remediation.store import save_finding_artifact, save_record


@dataclass(frozen=True, slots=True)
class WorkflowResult:
    finding_id: str
    exploitability: ExploitabilityProof
    plan: RemediationPlan
    attempt: PatchAttempt
    verification: VerificationReport
    risk_delta: RiskDelta

    @property
    def decision(self) -> str:
        return self.verification.decision

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id,
            "exploitability": self.exploitability.to_dict(),
            "plan": self.plan.to_dict(),
            "attempt": self.attempt.to_dict(),
            "verification": self.verification.to_dict(),
            "risk_delta": self.risk_delta.to_dict(),
            "decision": self.decision,
        }


def run_remediation(
    repo_root: Path, finding: Finding, *,
    scenario: str = "safe", patch_diff: str = "", patch_fixes_finding: bool | None = None,
    persist: bool = True,
) -> WorkflowResult:
    (repo_root / ".codetrials" / "kernel").mkdir(parents=True, exist_ok=True)

    exploitability = verify_finding(finding, generate_regression_test=True)
    plan = compile_plan(finding)
    attempt = run_attempt(
        repo_root, finding.finding_id, plan, scenario=scenario, patch_diff=patch_diff or None,
    )
    verification = verify_patch(
        finding, attempt, plan, patch_diff=patch_diff,
        patch_fixes_finding=patch_fixes_finding,
    )
    risk_delta = compute_risk_delta(finding, exploitability, verification)

    result = WorkflowResult(
        finding.finding_id, exploitability, plan, attempt, verification, risk_delta
    )
    if persist:
        save_record(repo_root, "exploitability", finding.finding_id, exploitability.to_dict())
        save_record(repo_root, "plans", finding.finding_id, plan.to_dict())
        save_record(repo_root, "attempts", attempt.attempt_id, attempt.to_dict())
        save_record(repo_root, "verification", finding.finding_id, verification.to_dict())
        save_finding_artifact(
            repo_root, finding.finding_id, "attempt-latest.json", attempt.to_dict()
        )
        save_finding_artifact(
            repo_root, finding.finding_id, "workflow-result.json", result.to_dict()
        )
    return result


def workflow_report_html(title: str, result: WorkflowResult) -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{title}</title></head><body>"
        f"<h1>{title}</h1>"
        f"<p>Finding: {result.finding_id}</p>"
        f"<p>Exploitability: <b>{result.exploitability.verification_status}</b></p>"
        f"<p>Decision: <b>{result.decision}</b></p>"
        f"<p>Risk reduced: <b>{result.risk_delta.risk_reduced}</b></p>"
        f"<p>Reason codes: {', '.join(result.verification.reason_codes) or 'none'}</p>"
        "<p><em>Public-safe: categories, buckets, and hashes only.</em></p>"
        "</body></html>\n"
    )
