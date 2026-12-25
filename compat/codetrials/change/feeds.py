"""Aggregate-only Trust, Intelligence, and Console feeds for Agentic Change Assurance.

The feeds intentionally export buckets and artifact hashes only. They do not include raw source,
diffs, prompts, completions, logs, file paths, repo names, URLs, people, emails, secrets, or
customer data. This lets existing Trust/Intelligence/Console surfaces learn from change assurance
outcomes without absorbing private implementation details.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.proof import proof_from_dict, verify_proof
from codetrials.change.store import load_latest

FEED_VERSION = "3.3"

CHANGE_FEED_ARTIFACTS: tuple[str, ...] = (
    "change-record.json",
    "scanner-evidence.json",
    "agentic-context.json",
    "coactive-change-risk.json",
    "change-policy-decision.json",
    "change-evidence-bundle.json",
    "agentic-change-provenance.json",
    "change-assurance-proof.json",
)

AGGREGATE_FIELDS: tuple[str, ...] = (
    "recommendation_bucket",
    "scanner_status_bucket",
    "mcp_posture_bucket",
    "coactive_conflict_bucket",
    "policy_decision_bucket",
    "proof_status_bucket",
    "evidence_freshness_bucket",
)

_ALLOWED_BUCKETS: frozenset[str] = frozenset({
    "approve_with_evidence",
    "require_human_review",
    "block_until_fixed",
    "insufficient_evidence",
    "passed",
    "failed",
    "warning",
    "missing",
    "unknown",
    "low",
    "medium",
    "high",
    "critical",
    "current",
    "fresh",
    "stale",
    "valid",
    "invalid",
    "change_approved_with_evidence",
    "change_requires_review",
    "change_blocked_until_fixed",
    "change_insufficient_evidence",
    "change_evidence_invalid",
    "change_scanner_evidence_missing",
    "change_context_missing",
    "change_proof_valid",
    "change_proof_invalid",
})


def load_change_artifacts(repo_root: Path) -> dict[str, object]:
    """Load latest change artifacts that are safe to reduce into aggregate feeds."""
    artifacts: dict[str, object] = {}
    for name in CHANGE_FEED_ARTIFACTS:
        value = load_latest(repo_root, name)
        if value is not None:
            artifacts[name] = value
    return artifacts


def _mapping(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _bucket(value: object, default: str = "unknown") -> str:
    text = str(value or default)
    return text if text in _ALLOWED_BUCKETS else default


def _proof_status(proof_artifact: object) -> str:
    if not isinstance(proof_artifact, dict):
        return "missing"
    try:
        raw = cast("dict[str, object]", proof_artifact)
        return "valid" if verify_proof(proof_from_dict(raw)) else "invalid"
    except (TypeError, ValueError):
        return "invalid"


def build_aggregate_projection(artifacts: dict[str, object]) -> dict[str, str]:
    """Build the required seven-bucket projection for change Trust/Intelligence feeds."""
    scanner = _mapping(artifacts.get("scanner-evidence.json"))
    context = _mapping(artifacts.get("agentic-context.json"))
    conflicts = _mapping(artifacts.get("coactive-change-risk.json"))
    policy = _mapping(artifacts.get("change-policy-decision.json"))
    return {
        "recommendation_bucket": _bucket(
            policy.get("recommendation"), "insufficient_evidence"),
        "scanner_status_bucket": _bucket(scanner.get("overall_status_bucket"), "missing"),
        "mcp_posture_bucket": _bucket(context.get("mcp_posture_bucket"), "unknown"),
        "coactive_conflict_bucket": _bucket(
            conflicts.get("overall_conflict_risk_bucket"), "unknown"),
        "policy_decision_bucket": _bucket(
            policy.get("decision_state"), "change_insufficient_evidence"),
        "proof_status_bucket": _proof_status(artifacts.get("change-assurance-proof.json")),
        "evidence_freshness_bucket": _bucket(
            context.get("evidence_freshness_bucket"), "unknown"),
    }


def _artifact_hashes(artifacts: dict[str, object]) -> dict[str, str]:
    return {name: hash_obj(artifacts[name]) for name in CHANGE_FEED_ARTIFACTS if name in artifacts}


def _missing_systems(artifacts: dict[str, object]) -> list[str]:
    return [name.removesuffix(".json") for name in CHANGE_FEED_ARTIFACTS if name not in artifacts]


def _base_feed(
    *,
    feed_type: str,
    artifacts: dict[str, object],
) -> dict[str, object]:
    projection = build_aggregate_projection(artifacts)
    missing = _missing_systems(artifacts)
    return {
        "schema_version": FEED_VERSION,
        "feed_type": feed_type,
        "label": "local_demo",
        "state": "change_feed_ready" if not missing else "change_feed_partial",
        "privacy": (
            "aggregate-only change assurance feed; buckets and hashes only; no raw source, diffs, "
            "prompts, logs, location identifiers, project identifiers, network locators, "
            "credentials, contact identifiers, or customer data"
        ),
        "aggregate_buckets": projection,
        "artifact_hashes": _artifact_hashes(artifacts),
        "missing_systems": missing,
        "reason_codes": [
            "CHANGE_EVIDENCE_BUNDLE_READY" if "change-evidence-bundle.json" in artifacts
            else "CHANGE_POLICY_INSUFFICIENT_EVIDENCE"
        ],
    }


def build_trust_feed(
    artifacts: dict[str, object] | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    """Build a Trust feed from latest local artifacts or supplied artifacts."""
    loaded = load_change_artifacts(repo_root) if artifacts is None and repo_root is not None else (
        artifacts or {})
    feed = _base_feed(feed_type="trust_change_assurance", artifacts=loaded)
    buckets = cast("dict[str, str]", feed["aggregate_buckets"])
    feed["trust_signal"] = {
        "recommendation_bucket": buckets["recommendation_bucket"],
        "policy_decision_bucket": buckets["policy_decision_bucket"],
        "proof_status_bucket": buckets["proof_status_bucket"],
        "scanner_status_bucket": buckets["scanner_status_bucket"],
    }
    return feed


def build_intelligence_feed(
    artifacts: dict[str, object] | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    """Build an Intelligence contribution feed from latest local artifacts or supplied artifacts."""
    loaded = load_change_artifacts(repo_root) if artifacts is None and repo_root is not None else (
        artifacts or {})
    feed = _base_feed(feed_type="intelligence_change_assurance", artifacts=loaded)
    buckets = cast("dict[str, str]", feed["aggregate_buckets"])
    feed["intelligence_signal"] = {
        "contribution_category": "agentic_change_assurance",
        "sample_count_bucket": "one" if loaded else "none",
        "risk_bucket": buckets["coactive_conflict_bucket"],
        "proof_status_bucket": buckets["proof_status_bucket"],
    }
    return feed


def build_console_feed(
    artifacts: dict[str, object] | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    """Build a Unified Console feed from latest local artifacts or supplied artifacts."""
    loaded = load_change_artifacts(repo_root) if artifacts is None and repo_root is not None else (
        artifacts or {})
    feed = _base_feed(feed_type="console_change_assurance", artifacts=loaded)
    buckets = cast("dict[str, str]", feed["aggregate_buckets"])
    feed["console_signal"] = {
        "surface": "agentic_change_assurance",
        "summary_bucket": buckets["recommendation_bucket"],
        "risk_bucket": buckets["coactive_conflict_bucket"],
        "proof_status_bucket": buckets["proof_status_bucket"],
        "evidence_freshness_bucket": buckets["evidence_freshness_bucket"],
    }
    return feed


def validate_aggregate_feed(feed: dict[str, object]) -> dict[str, object]:
    """Validate that a feed contains only the expected aggregate projection and public-safe keys."""
    forbidden = find_forbidden_keys(feed)
    buckets = feed.get("aggregate_buckets")
    missing = [
        field for field in AGGREGATE_FIELDS
        if not isinstance(buckets, dict) or field not in buckets
    ]
    invalid_values: list[str] = []
    if isinstance(buckets, dict):
        for key, value in cast("dict[str, object]", buckets).items():
            if key in AGGREGATE_FIELDS and str(value) not in _ALLOWED_BUCKETS:
                invalid_values.append(key)
    valid = not forbidden and not missing and not invalid_values
    return {
        "valid": valid,
        "forbidden": forbidden,
        "missing_fields": missing,
        "invalid_values": invalid_values,
        "state": "change_feed_valid" if valid else "change_feed_invalid",
    }


def write_feed(out: Path, feed: dict[str, object]) -> Path:
    """Write a validated feed JSON file."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(feed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out


__all__ = [
    "AGGREGATE_FIELDS",
    "CHANGE_FEED_ARTIFACTS",
    "build_aggregate_projection",
    "build_console_feed",
    "build_intelligence_feed",
    "build_trust_feed",
    "load_change_artifacts",
    "validate_aggregate_feed",
    "write_feed",
]
