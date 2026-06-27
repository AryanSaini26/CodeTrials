"""Privacy-safe contribution schema for the CodeTrials Intelligence Network.

A contribution carries **only** coarse aggregate buckets and category labels. It
never contains source code, diffs, logs, prompts, file paths, repo names, company
names, usernames, emails, secrets, or any free text. Every value is constrained to
a small closed vocabulary so a contribution cannot smuggle identifying data.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import cast

SCHEMA_VERSION = "1.0"

# Closed vocabularies. Any value outside these sets is rejected on validation.
SOURCE_TYPES: frozenset[str] = frozenset(
    {"runtime_session", "pr_evaluation", "pilot", "benchmark"}
)
LANGUAGE_CATEGORIES: frozenset[str] = frozenset(
    {"python", "typescript", "go", "java", "rust", "unknown"}
)
TASK_CATEGORIES: frozenset[str] = frozenset(
    {"bugfix", "feature", "docs", "test", "refactor", "security", "ci", "dependency", "unknown"}
)
AGENT_CATEGORIES: frozenset[str] = frozenset(
    {"claude", "codex", "copilot", "cursor", "openhands", "devin_style", "gemini", "unknown"}
)
POLICY_DECISIONS: frozenset[str] = frozenset(
    {"allow", "warn", "block", "require_approval", "stage", "unknown"}
)
RISK_BUCKETS: frozenset[str] = frozenset({"low", "medium", "high", "critical"})
TRUST_BUCKETS: frozenset[str] = frozenset({"0-20", "21-40", "41-60", "61-80", "81-100"})
RUNTIME_ACTION_CATEGORIES: frozenset[str] = frozenset(
    {"write_file", "delete_file", "run_command", "network_request", "tool_call", "unknown"}
)
APPROVAL_OUTCOMES: frozenset[str] = frozenset(
    {"approved", "rejected", "expired", "not_required"}
)
DURATION_BUCKETS: frozenset[str] = frozenset({"<1m", "1-5m", "5-15m", "15-60m", ">60m"})
COST_BUCKETS: frozenset[str] = frozenset({"unknown", "<$1", "$1-5", "$5-20", ">$20"})
VERIFICATION_VALUES: frozenset[str] = frozenset({"pass", "fail", "unknown", "not_run"})

# Finding categories are an open-ish vocabulary but must be snake_case labels with
# no spaces, paths, or identifiers. Anything that looks like free text is rejected.
_FINDING_CATEGORY_MAX = 64

# Field names that must never appear in a contribution payload (defense in depth on
# top of the cloud/telemetry redaction guards).
FORBIDDEN_FIELDS: frozenset[str] = frozenset(
    {
        "source", "source_code", "code", "diff", "patch", "logs", "log", "stdout",
        "stderr", "prompt", "prompts", "slack", "slack_text", "pr_title", "pr_body",
        "issue_title", "issue_body", "file_path", "path", "paths", "repo", "repo_name",
        "company", "company_name", "username", "user", "email", "secret", "secrets",
        "hidden_output", "comment", "comments", "content", "raw",
    }
)


class ContributionSchemaError(ValueError):
    """Raised when a contribution payload violates the schema or privacy rules."""


@dataclass(frozen=True, slots=True)
class VerificationSummary:
    public_tests: str = "unknown"
    hidden_tests: str = "unknown"
    security_scan: str = "unknown"

    def to_dict(self) -> dict[str, str]:
        return {
            "public_tests": self.public_tests,
            "hidden_tests": self.hidden_tests,
            "security_scan": self.security_scan,
        }


@dataclass(frozen=True, slots=True)
class Contribution:
    """A single privacy-safe aggregate observation."""

    contribution_id: str
    created_at: str
    codetrials_version: str
    source_type: str
    language_category: str = "unknown"
    task_category: str = "unknown"
    agent_category: str = "unknown"
    agent_vendor_category: str = "unknown"
    policy_decision: str = "unknown"
    finding_categories: tuple[str, ...] = ()
    risk_score_bucket: str = "low"
    trust_score_bucket: str = "41-60"
    runtime_action_categories: tuple[str, ...] = ()
    approval_outcome: str = "not_required"
    verification: VerificationSummary = field(default_factory=VerificationSummary)
    duration_bucket: str = "unknown"
    cost_bucket: str = "unknown"
    schema_version: str = SCHEMA_VERSION
    privacy_level: str = "anonymous_aggregate"

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "contribution_id": self.contribution_id,
            "created_at": self.created_at,
            "codetrials_version": self.codetrials_version,
            "privacy_level": self.privacy_level,
            "source_type": self.source_type,
            "language_category": self.language_category,
            "task_category": self.task_category,
            "agent_category": self.agent_category,
            "agent_vendor_category": self.agent_vendor_category,
            "policy_decision": self.policy_decision,
            "finding_categories": list(self.finding_categories),
            "risk_score_bucket": self.risk_score_bucket,
            "trust_score_bucket": self.trust_score_bucket,
            "runtime_action_categories": list(self.runtime_action_categories),
            "approval_outcome": self.approval_outcome,
            "verification_summary": self.verification.to_dict(),
            "duration_bucket": self.duration_bucket,
            "cost_bucket": self.cost_bucket,
        }


def risk_score_bucket(score: float) -> str:
    """Map a 0..1 runtime risk score into a coarse bucket."""
    if score >= 0.8:
        return "critical"
    if score >= 0.6:
        return "high"
    if score >= 0.3:
        return "medium"
    return "low"


def trust_score_bucket(score: float) -> str:
    """Map a 0..100 trust score into a coarse band."""
    if score <= 20:
        return "0-20"
    if score <= 40:
        return "21-40"
    if score <= 60:
        return "41-60"
    if score <= 80:
        return "61-80"
    return "81-100"


def duration_bucket(seconds: float | None) -> str:
    if seconds is None:
        return "<1m"
    minutes = seconds / 60.0
    if minutes < 1:
        return "<1m"
    if minutes < 5:
        return "1-5m"
    if minutes < 15:
        return "5-15m"
    if minutes < 60:
        return "15-60m"
    return ">60m"


def cost_bucket(usd: float | None) -> str:
    if usd is None:
        return "unknown"
    if usd < 1:
        return "<$1"
    if usd < 5:
        return "$1-5"
    if usd < 20:
        return "$5-20"
    return ">$20"


def _is_safe_category(label: str) -> bool:
    if not label or len(label) > _FINDING_CATEGORY_MAX:
        return False
    # Snake-case category labels only: lowercase letters, digits, underscores.
    return all(ch.islower() or ch.isdigit() or ch == "_" for ch in label)


def validate_contribution(payload: Mapping[str, object]) -> list[str]:
    """Return a list of human-readable problems; empty means the payload is valid."""
    problems: list[str] = []

    forbidden = FORBIDDEN_FIELDS & set(payload)
    if forbidden:
        problems.append(f"forbidden fields present: {sorted(forbidden)}")

    def _check(field_name: str, allowed: frozenset[str]) -> None:
        value = payload.get(field_name)
        if not isinstance(value, str) or value not in allowed:
            problems.append(f"{field_name} must be one of {sorted(allowed)} (got {value!r})")

    if payload.get("schema_version") != SCHEMA_VERSION:
        problems.append(f"schema_version must be {SCHEMA_VERSION!r}")
    if payload.get("privacy_level") != "anonymous_aggregate":
        problems.append("privacy_level must be 'anonymous_aggregate'")

    _check("source_type", SOURCE_TYPES)
    _check("language_category", LANGUAGE_CATEGORIES)
    _check("task_category", TASK_CATEGORIES)
    _check("agent_category", AGENT_CATEGORIES)
    _check("policy_decision", POLICY_DECISIONS)
    _check("risk_score_bucket", RISK_BUCKETS)
    _check("trust_score_bucket", TRUST_BUCKETS)
    _check("approval_outcome", APPROVAL_OUTCOMES)
    _check("duration_bucket", DURATION_BUCKETS)
    _check("cost_bucket", COST_BUCKETS)

    findings = payload.get("finding_categories")
    if not isinstance(findings, list):
        problems.append("finding_categories must be a list")
    else:
        for item in cast("list[object]", findings):
            if not isinstance(item, str) or not _is_safe_category(item):
                problems.append(f"finding category looks unsafe: {item!r}")

    actions = payload.get("runtime_action_categories")
    if not isinstance(actions, list):
        problems.append("runtime_action_categories must be a list")
    else:
        for item in cast("list[object]", actions):
            if not isinstance(item, str) or item not in RUNTIME_ACTION_CATEGORIES:
                problems.append(f"runtime action category invalid: {item!r}")

    verification = payload.get("verification_summary")
    if not isinstance(verification, dict):
        problems.append("verification_summary must be an object")
    else:
        vdict = cast("dict[str, object]", verification)
        for key in ("public_tests", "hidden_tests", "security_scan"):
            val = vdict.get(key)
            if not isinstance(val, str) or val not in VERIFICATION_VALUES:
                problems.append(f"verification_summary.{key} invalid: {val!r}")

    return problems


def assert_valid(payload: Mapping[str, object]) -> None:
    problems = validate_contribution(payload)
    if problems:
        raise ContributionSchemaError("; ".join(problems))


def contribution_fingerprint(payload: Mapping[str, object]) -> str:
    """A stable id derived only from the privacy-safe category fields."""
    import json

    safe = {k: v for k, v in payload.items() if k not in {"contribution_id", "created_at"}}
    canonical = json.dumps(safe, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
