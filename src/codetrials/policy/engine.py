"""Evaluate persisted runs against a CodeTrials policy."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import yaml

from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord, FindingRecord
from codetrials.policy.decisions import Decision, PolicyReport, RunDecision
from codetrials.policy.schema import PolicyConfig

POLICY_FILENAME = "codetrials.policy.yaml"


class PolicyError(ValueError):
    """Raised when a policy file cannot be read or validated."""


def load_policy(repo_root: Path) -> PolicyConfig:
    """Load ``codetrials.policy.yaml`` if present, else the built-in default."""
    path = repo_root / POLICY_FILENAME
    if not path.is_file():
        return PolicyConfig()
    try:
        parsed = cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    except yaml.YAMLError as error:
        raise PolicyError(f"invalid policy YAML in {path}: {error}") from error
    if parsed is None:
        return PolicyConfig()
    if not isinstance(parsed, dict):
        raise PolicyError(f"policy file {path} must be a mapping")
    mapping = cast("dict[str, object]", parsed)
    body = mapping.get("policy", mapping)
    try:
        return PolicyConfig.model_validate(body)
    except Exception as error:  # pydantic ValidationError
        raise PolicyError(f"invalid policy in {path}: {error}") from error


def evaluate_policy(
    history: RunRepository, suite_run_id: str, policy: PolicyConfig
) -> PolicyReport:
    """Evaluate every agent run in a suite run against the policy."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise PolicyError(f"unknown suite run: {suite_run_id}")
    decisions = tuple(
        evaluate_run(record, history.list_findings(record.id), policy)
        for record in history.list_agent_runs(suite_run_id)
    )
    return PolicyReport(
        suite_run_id=suite_run_id,
        suite_name=suite.suite_name,
        mode=policy.mode,
        decisions=decisions,
    )


def evaluate_run(
    record: AgentRunRecord,
    findings: tuple[FindingRecord, ...],
    policy: PolicyConfig,
) -> RunDecision:
    """Decide a single run's outcome under the policy."""
    categories = {finding.category for finding in findings}
    block_reasons = [category for category in policy.block_on if category in categories]
    if (
        policy.max_risk_score is not None
        and record.risk_penalty > policy.max_risk_score
    ):
        block_reasons.append(
            f"risk_penalty {record.risk_penalty:.0f} exceeds max {policy.max_risk_score}"
        )
    approval_reasons = [
        category for category in policy.require_approval_on if category in categories
    ]
    decision: Decision = (
        "blocked"
        if block_reasons
        else "review_required"
        if approval_reasons
        else "allowed"
    )
    return RunDecision(
        run_id=record.run_id,
        agent_name=record.agent_name,
        task_id=record.task_id,
        attempt=record.attempt,
        decision=decision,
        block_reasons=tuple(block_reasons),
        approval_reasons=tuple(approval_reasons),
        risk_penalty=record.risk_penalty,
    )
