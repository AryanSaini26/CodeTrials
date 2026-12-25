"""Build privacy-safe Intelligence Network contributions from local history.

Contributions are derived entirely from the local CodeTrials database. Each
observation is reduced to coarse buckets and category labels (see
:mod:`codetrials.intelligence.schema`). Before anything leaves the machine the
payload is run through the same two redaction guards used by cloud uploads and
telemetry, plus the schema validator, so a contribution cannot carry source code,
diffs, prompts, paths, names, or secrets.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.db import RunRepository
from codetrials.intelligence.schema import (
    Contribution,
    ContributionSchemaError,
    VerificationSummary,
    assert_valid,
    cost_bucket,
    duration_bucket,
    risk_score_bucket,
    trust_score_bucket,
)

_AGENT_CATEGORY = {
    "claude-code": ("claude", "anthropic"),
    "claude": ("claude", "anthropic"),
    "codex": ("codex", "openai"),
    "openai-codex": ("codex", "openai"),
    "copilot": ("copilot", "github"),
    "github-copilot": ("copilot", "github"),
    "cursor": ("cursor", "cursor"),
    "openhands": ("openhands", "openhands"),
    "devin": ("devin_style", "cognition"),
    "gemini": ("gemini", "google"),
}

# Runtime action types -> coarse runtime action categories.
_ACTION_CATEGORY = {
    "write_file": "write_file",
    "delete_file": "delete_file",
    "run_command": "run_command",
    "shell_command": "run_command",
    "network_request": "network_request",
    "tool_call": "tool_call",
}

# Runtime decision -> policy_decision bucket.
_DECISION_TO_POLICY = {
    "allow": "allow",
    "block": "block",
    "stage": "stage",
    "rewrite": "warn",
    "require_approval": "require_approval",
    "defer": "require_approval",
}

_LANGUAGE_TAGS = {"python", "typescript", "go", "java", "rust"}
_TASK_TAGS = {"bugfix", "feature", "docs", "test", "refactor", "security", "ci", "dependency"}


class ContributionError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ContributionBundle:
    """A preview-able set of contributions plus a privacy summary."""

    contributions: tuple[Contribution, ...]
    generated_at: str

    def to_payload(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "generated_at": self.generated_at,
            "codetrials_version": __version__,
            "count": len(self.contributions),
            "contributions": [c.to_dict() for c in self.contributions],
        }


def _agent_category(agent_name: str) -> tuple[str, str]:
    key = agent_name.lower().strip()
    for marker, value in _AGENT_CATEGORY.items():
        if marker in key:
            return value
    return ("unknown", "unknown")


def _task_and_language(tags: tuple[str, ...]) -> tuple[str, str]:
    task = "unknown"
    language = "unknown"
    for tag in tags:
        low = tag.lower()
        if low in _TASK_TAGS and task == "unknown":
            task = low
        if low in _LANGUAGE_TAGS and language == "unknown":
            language = low
    return task, language


def _pr_status_to_policy(status: str) -> str:
    return {"passed": "allow", "blocked": "block", "failed": "warn"}.get(status, "unknown")


def _contribution_from_agent_run(history: RunRepository, run_id: str) -> Contribution | None:
    record = history.get_agent_run(run_id)
    if record is None:
        return None
    agent_category, vendor = _agent_category(record.agent_name)
    task, language = _task_and_language(record.task_tags)
    findings = history.list_findings(record.id)
    categories = tuple(sorted({f.category for f in findings}))
    has_hidden_fail = "public_pass_hidden_fail" in categories
    has_security = bool(
        {f.category for f in findings}
        & {"secret_detected", "insecure_code", "auth_code_change", "dangerous_command"}
    )
    duration_s = record.duration_ms / 1000.0 if record.duration_ms else None
    return Contribution(
        contribution_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        source_type="pr_evaluation",
        language_category=language,
        task_category=task,
        agent_category=agent_category,
        agent_vendor_category=vendor,
        policy_decision=_pr_status_to_policy(record.status),
        finding_categories=categories,
        risk_score_bucket=risk_score_bucket(min(1.0, record.risk_penalty)),
        trust_score_bucket=trust_score_bucket(record.final_score * 100),
        runtime_action_categories=(),
        approval_outcome="not_required",
        verification=VerificationSummary(
            public_tests="pass" if record.status == "passed" else "fail",
            hidden_tests="fail" if has_hidden_fail else "unknown",
            security_scan="fail" if has_security else "pass",
        ),
        duration_bucket=duration_bucket(duration_s),
        cost_bucket=cost_bucket(record.estimated_cost_usd),
    )


def _contribution_from_session(history: RunRepository, session_id: str) -> Contribution | None:
    session = history.get_runtime_session(session_id)
    if session is None:
        return None
    agent_category, vendor = _agent_category(session.agent_name)
    timeline = history.list_runtime_actions(session_id)
    action_categories: set[str] = set()
    decisions: list[str] = []
    max_risk = 0.0
    for entry in timeline:
        action_categories.add(_ACTION_CATEGORY.get(entry.action.action_type, "unknown"))
        max_risk = max(max_risk, entry.action.risk_score)
        for decision in entry.decisions:
            decisions.append(decision.decision)
    policy = "allow"
    for candidate in ("block", "require_approval", "stage", "rewrite"):
        if candidate in decisions:
            policy = _DECISION_TO_POLICY[candidate]
            break
    return Contribution(
        contribution_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        source_type="runtime_session",
        agent_category=agent_category,
        agent_vendor_category=vendor,
        policy_decision=policy,
        risk_score_bucket=risk_score_bucket(max_risk),
        runtime_action_categories=tuple(sorted(action_categories)),
        approval_outcome="not_required",
        duration_bucket="<1m",
        cost_bucket="unknown",
    )


def build_contributions(history: RunRepository, *, limit: int = 200) -> ContributionBundle:
    """Build a privacy-safe contribution bundle from recent local history."""
    contributions: list[Contribution] = []
    for suite in history.list_suite_runs(limit):
        for run in history.list_agent_runs(suite.id):
            contribution = _contribution_from_agent_run(history, run.id)
            if contribution is not None:
                contributions.append(contribution)
    for session in history.list_runtime_sessions(limit):
        contribution = _contribution_from_session(history, session.id)
        if contribution is not None:
            contributions.append(contribution)

    bundle = ContributionBundle(
        contributions=tuple(contributions),
        generated_at=datetime.now(UTC).isoformat(),
    )
    _assert_bundle_safe(bundle)
    return bundle


def _assert_bundle_safe(bundle: ContributionBundle) -> None:
    from codetrials.cloud.redaction import CloudRedactionError, assert_upload_safe
    from codetrials.telemetry.redaction import TelemetryError, assert_no_forbidden

    payload = bundle.to_payload()
    try:
        assert_no_forbidden(payload)
        assert_upload_safe(payload)
    except (TelemetryError, CloudRedactionError) as error:
        raise ContributionError(f"contribution payload is not safe: {error}") from error
    for contribution in bundle.contributions:
        try:
            assert_valid(contribution.to_dict())
        except ContributionSchemaError as error:
            raise ContributionError(f"contribution failed schema validation: {error}") from error


# --- Preview / consent / status -------------------------------------------------

def _intel_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence"


def _consent_path(repo_root: Path) -> Path:
    return _intel_dir(repo_root) / "consent.json"


def preview_path(repo_root: Path) -> Path:
    return _intel_dir(repo_root) / "preview.json"


def write_preview(repo_root: Path, bundle: ContributionBundle) -> Path:
    path = preview_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bundle.to_payload(), indent=2) + "\n", encoding="utf-8")
    return path


def is_opted_in(repo_root: Path) -> bool:
    path = _consent_path(repo_root)
    if not path.is_file():
        return False
    try:
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return False
    return raw.get("consent") is True


def set_consent(repo_root: Path, value: bool) -> None:
    path = _consent_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"consent": value, "updated_at": datetime.now(UTC).isoformat()}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def contribution_status(repo_root: Path) -> dict[str, object]:
    contributed_dir = _intel_dir(repo_root) / "contributed"
    receipts = sorted(contributed_dir.glob("*.json")) if contributed_dir.is_dir() else []
    return {
        "consent": is_opted_in(repo_root),
        "preview_exists": preview_path(repo_root).is_file(),
        "contributions_made": len(receipts),
        "local_only": not is_opted_in(repo_root),
    }
