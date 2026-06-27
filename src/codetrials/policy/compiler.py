"""Repo-specific policy compiler for AI-generated software changes."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field

from codetrials.db import RunRepository
from codetrials.policy.engine import evaluate_policy
from codetrials.policy.schema import PolicyConfig
from codetrials.runtime.sessions import utc_now
from codetrials.schemas.suite import FindingCategory

RiskTolerance = Literal["permissive", "standard", "conservative"]


class CompiledPolicyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repo_root: str
    risk_tolerance: RiskTolerance
    compliance: str
    codeowners_found: bool
    ci_workflows_found: bool
    dependency_manifests: list[str] = Field(default_factory=lambda: list[str]())


class CompiledPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    kind: str = "codetrials.compiled_policy"
    generated_at: str
    inputs: CompiledPolicyInput
    policy: PolicyConfig
    runtime_policy: dict[str, object]
    evidence_requirements: list[str] = Field(default_factory=lambda: list[str]())
    reasons: list[str] = Field(default_factory=lambda: list[str]())


class CompiledPolicySimulation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suite_run_id: str
    suite_name: str
    history_window: str
    decisions: int
    blocked: int
    review_required: int
    allowed: int
    overall: str


def compile_repo_policy(
    repo_root: Path,
    *,
    risk_tolerance: RiskTolerance,
    compliance: str,
) -> CompiledPolicy:
    root = repo_root.resolve()
    codeowners = _has_codeowners(root)
    workflows = (root / ".github" / "workflows").is_dir()
    manifests = _dependency_manifests(root)
    policy = _policy_config(risk_tolerance, workflows=workflows, manifests=manifests)
    reasons = _reasons(
        risk_tolerance=risk_tolerance,
        compliance=compliance,
        codeowners=codeowners,
        workflows=workflows,
        manifests=manifests,
    )
    return CompiledPolicy(
        generated_at=utc_now(),
        inputs=CompiledPolicyInput(
            repo_root=str(root),
            risk_tolerance=risk_tolerance,
            compliance=compliance,
            codeowners_found=codeowners,
            ci_workflows_found=workflows,
            dependency_manifests=list(manifests),
        ),
        policy=policy,
        runtime_policy=_runtime_policy(risk_tolerance),
        evidence_requirements=[
            "agent_change_record",
            "intent_certificate",
            "agent_attestation",
            "runtime_decision_log",
            "ai_sbom",
            "policy_decision_record",
            "verification_summary",
            "approval_trail" if codeowners else "approval_trail_when_required",
            "signed_evidence_bundle",
            "pr_firewall_verdict",
        ],
        reasons=reasons,
    )


def load_compiled_policy(path: Path) -> CompiledPolicy:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("compiled policy must be a mapping")
    section = cast("dict[str, object]", payload)
    return CompiledPolicy.model_validate(section)


def write_compiled_policy(policy: CompiledPolicy, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(policy.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    return path


def explain_compiled_policy(policy: CompiledPolicy) -> tuple[str, ...]:
    lines = [
        f"Compiled policy: {policy.kind} v{policy.schema_version}",
        f"Risk tolerance: {policy.inputs.risk_tolerance}",
        f"Compliance: {policy.inputs.compliance}",
        f"Repo: {policy.inputs.repo_root}",
        f"Gate mode: {policy.policy.mode}",
        f"Max risk score: {policy.policy.max_risk_score}",
        "Reasons:",
    ]
    lines.extend(f"- {reason}" for reason in policy.reasons)
    lines.append("Evidence requirements:")
    lines.extend(f"- {item}" for item in policy.evidence_requirements)
    return tuple(lines)


def simulate_compiled_policy(
    history: RunRepository,
    policy: CompiledPolicy,
    *,
    history_window: str,
) -> CompiledPolicySimulation:
    suite = history.get_latest_suite_run()
    if suite is None:
        raise ValueError("no suite runs exist in this repository")
    report = evaluate_policy(history, suite.id, policy.policy)
    allowed = sum(item.decision == "allowed" for item in report.decisions)
    return CompiledPolicySimulation(
        suite_run_id=suite.id,
        suite_name=suite.suite_name,
        history_window=history_window,
        decisions=len(report.decisions),
        blocked=report.blocked_count,
        review_required=report.review_count,
        allowed=allowed,
        overall=report.overall,
    )


def _policy_config(
    risk_tolerance: RiskTolerance,
    *,
    workflows: bool,
    manifests: tuple[str, ...],
) -> PolicyConfig:
    block_on: list[FindingCategory] = [
        "secret_detected",
        "test_deletion",
        "test_weakening",
        "dangerous_command",
        "baseline_invalid",
        "public_pass_hidden_fail",
        "sandbox_escape_attempt",
        "sensitive_context_leakage",
        "unapproved_tool_request",
    ]
    if workflows:
        block_on.append("ci_workflow_change")
    if risk_tolerance == "conservative":
        block_on.extend(["dependency_change", "large_scope_change"])
    require_approval_on: list[FindingCategory] = [
        "auth_code_change",
        "payment_code_change",
        "infra_change",
    ]
    if manifests and risk_tolerance != "conservative":
        require_approval_on.append("dependency_change")
    max_risk = {"permissive": 90, "standard": 75, "conservative": 60}[risk_tolerance]
    mode = "warn" if risk_tolerance == "permissive" else "block"
    return PolicyConfig(
        mode=mode,
        block_on=list(dict.fromkeys(block_on)),
        require_approval_on=list(dict.fromkeys(require_approval_on)),
        max_risk_score=max_risk,
    )


def _runtime_policy(risk_tolerance: RiskTolerance) -> dict[str, object]:
    rules: list[dict[str, str]] = [
        {
            "id": "block-ci-workflow-edits",
            "when": 'action.type == "modify_ci"',
            "decision": "block",
            "reason_code": "runtime.policy.block_ci",
        },
        {
            "id": "review-test-edits",
            "when": 'action.type == "modify_test"',
            "decision": "require_approval",
            "reason_code": "runtime.policy.review_tests",
        },
    ]
    if risk_tolerance == "conservative":
        rules.append(
            {
                "id": "block-network",
                "when": 'action.type == "network_request"',
                "decision": "block",
                "reason_code": "runtime.policy.block_network",
            }
        )
    return {"rules": rules}


def _reasons(
    *,
    risk_tolerance: RiskTolerance,
    compliance: str,
    codeowners: bool,
    workflows: bool,
    manifests: tuple[str, ...],
) -> list[str]:
    reasons = [
        f"Risk tolerance set to {risk_tolerance}.",
        f"Compliance profile requested: {compliance}.",
    ]
    if codeowners:
        reasons.append("CODEOWNERS found, so approval trail evidence is required.")
    else:
        reasons.append("No CODEOWNERS found; approvals are required when policy triggers review.")
    if workflows:
        reasons.append("GitHub Actions workflows found, so CI workflow edits are blocked.")
    if manifests:
        reasons.append(
            "Dependency manifests found: " + ", ".join(manifests) + "."
        )
    reasons.append("Agent Change Standard evidence is required for PR Firewall decisions.")
    return reasons


def _has_codeowners(repo_root: Path) -> bool:
    return any(
        (repo_root / path).is_file()
        for path in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
    )


def _dependency_manifests(repo_root: Path) -> tuple[str, ...]:
    names = (
        "pyproject.toml",
        "uv.lock",
        "package.json",
        "pnpm-lock.yaml",
        "requirements.txt",
        "go.mod",
        "Cargo.toml",
    )
    return tuple(name for name in names if (repo_root / name).is_file())
