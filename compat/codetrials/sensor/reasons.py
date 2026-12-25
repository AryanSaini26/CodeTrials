"""Sensor Runtime decision states and canonical vocabularies (v2.8).

The Sensor Runtime does not introduce a new access/detection taxonomy — it reuses the
Gateway/Enterprise/Red Team/ADR/Trust reason codes for downstream decisions. This module adds the
sensor lifecycle states, event categories, source systems, agent categories, export formats,
privacy profiles, and the ``SENSOR_*`` reason codes. Public-safe: codes, categories, and buckets
only. Nothing here stores source code, prompts, diffs, logs, secrets, paths, or repo names.
"""

from __future__ import annotations

from dataclasses import dataclass

# Sensor lifecycle and decision states.
SENSOR_STATES: tuple[str, ...] = (
    "sensor_ready",
    "sensor_schema_valid",
    "sensor_schema_invalid",
    "sensor_privacy_policy_ready",
    "sensor_privacy_policy_invalid",
    "sensor_event_ingested",
    "sensor_event_rejected_privacy",
    "sensor_event_normalized",
    "sensor_event_store_valid",
    "sensor_event_store_invalid",
    "sensor_export_ready",
    "sensor_replay_complete",
    "sensor_replay_failed",
    "sensor_feed_ready",
    "sensor_proof_valid",
    "sensor_proof_invalid",
)

# Canonical telemetry event categories.
EVENT_CATEGORIES: tuple[str, ...] = (
    "agent_session_started",
    "agent_session_finished",
    "agent_tool_call",
    "agent_command_run",
    "github_webhook_event",
    "github_pr_event",
    "github_check_event",
    "github_workflow_event",
    "mcp_tool_call",
    "mcp_server_event",
    "mcp_auth_event",
    "ci_workflow_run",
    "ci_check_event",
    "credential_decision",
    "dataflow_decision",
    "gateway_decision",
    "adr_detection",
    "trust_evidence",
    "privacy_rejection",
    "replay_event",
    "unknown",
)

# Source systems that produce telemetry.
SOURCE_SYSTEMS: tuple[str, ...] = (
    "github",
    "mcp",
    "ci",
    "local_agent",
    "gateway",
    "adr",
    "trust",
    "redteam",
    "skillchain",
    "workgraph",
    "agentops",
    "pilot",
    "runtime",
    "unknown",
)

# Agent categories.
AGENT_CATEGORIES: tuple[str, ...] = (
    "claude_code",
    "codex",
    "cursor",
    "copilot",
    "devin",
    "openhands",
    "internal",
    "custom",
    "unknown",
)

# Tool categories.
TOOL_CATEGORIES: tuple[str, ...] = (
    "git",
    "github",
    "ci",
    "shell",
    "mcp",
    "network",
    "database",
    "secrets",
    "unknown",
)

# Server categories (MCP / tool servers).
SERVER_CATEGORIES: tuple[str, ...] = ("local", "remote", "unknown")

# Permission categories.
PERMISSION_CATEGORIES: tuple[str, ...] = (
    "file_read",
    "file_write",
    "github_pr_create",
    "github_read",
    "ci_write",
    "network_access",
    "secret_read",
    "database_access",
    "unknown",
)

# Credential scope categories.
CREDENTIAL_SCOPE_CATEGORIES: tuple[str, ...] = (
    "read_only",
    "write_limited",
    "admin_like",
    "unknown",
)

# Data labels (never raw data — labels only).
DATA_LABELS: tuple[str, ...] = (
    "repo_internal",
    "repo_public",
    "config",
    "dependency",
    "test_fixture",
    "credential_scope",
    "unknown",
)

# Decision categories (reused from Gateway/ADR taxonomy).
DECISION_CATEGORIES: tuple[str, ...] = (
    "allow",
    "warn",
    "block",
    "approval_required",
    "quarantine",
    "kill_session",
    "unknown",
)

# Export formats.
EXPORT_FORMATS: tuple[str, ...] = (
    "otlp_json",
    "jsonl",
    "splunk_hec",
    "elastic",
    "sigma",
    "markdown",
)

# Privacy profiles.
PRIVACY_PROFILES: tuple[str, ...] = ("source_free", "strict", "internal_demo")
DEFAULT_PRIVACY_PROFILE = "source_free"

# MCP auth posture check categories.
MCP_AUTH_CHECKS: tuple[str, ...] = (
    "mcp_auth_present",
    "mcp_auth_missing",
    "mcp_oauth_metadata_present",
    "mcp_oauth_metadata_missing",
    "mcp_resource_indicator_present",
    "mcp_resource_indicator_missing",
    "mcp_token_audience_validated",
    "mcp_token_audience_unknown",
    "mcp_scope_too_broad",
    "mcp_server_unattested",
    "mcp_tool_metadata_risk",
)

# GitHub webhook event categories that ingestion supports.
GITHUB_EVENT_CATEGORIES: tuple[str, ...] = (
    "pull_request",
    "pull_request_review",
    "issue_comment",
    "check_run",
    "check_suite",
    "workflow_run",
    "push",
    "repository",
    "installation",
    "membership",
)

# CI event categories.
CI_EVENT_CATEGORIES: tuple[str, ...] = (
    "workflow_run",
    "check_run",
    "check_suite",
    "job_status",
    "artifact_event",
    "required_check_status",
    "test_result_bucket",
    "scanner_result_bucket",
)

# Replay target systems.
REPLAY_TARGETS: tuple[str, ...] = ("gateway", "adr", "trust", "redteam")

# Buckets (never numeric precision).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
REPLAY_STATUSES: tuple[str, ...] = ("complete", "partial", "failed", "unknown")
PRIVACY_DECISIONS: tuple[str, ...] = ("accepted", "rejected", "unknown")
PROOF_STATUSES: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")


@dataclass(frozen=True, slots=True)
class SensorReasonCode:
    code: str
    severity: str
    default_decision: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "default_decision": self.default_decision,
            "description": self.description,
        }


SENSOR_REASON_CODES: tuple[SensorReasonCode, ...] = (
    SensorReasonCode(
        "SENSOR_SCHEMA_VALID", "info", "sensor_schema_valid",
        "Agent telemetry schema is valid."),
    SensorReasonCode(
        "SENSOR_PRIVACY_POLICY_READY", "info", "sensor_privacy_policy_ready",
        "Sensor privacy policy is valid and ready."),
    SensorReasonCode(
        "SENSOR_EVENT_INGESTED", "info", "sensor_event_ingested",
        "Sensor event was ingested."),
    SensorReasonCode(
        "SENSOR_EVENT_REJECTED_PRIVACY", "high", "sensor_event_rejected_privacy",
        "Sensor event was rejected because it contained forbidden private content."),
    SensorReasonCode(
        "SENSOR_EVENT_NORMALIZED", "info", "sensor_event_normalized",
        "Sensor event was normalized into canonical telemetry."),
    SensorReasonCode(
        "SENSOR_EVENT_STORE_VALID", "info", "sensor_event_store_valid",
        "Sensor event store integrity verification succeeded."),
    SensorReasonCode(
        "SENSOR_EVENT_STORE_INVALID", "critical", "sensor_event_store_invalid",
        "Sensor event store integrity verification failed."),
    SensorReasonCode(
        "SENSOR_EXPORT_READY", "info", "sensor_export_ready",
        "Telemetry export was generated."),
    SensorReasonCode(
        "SENSOR_REPLAY_COMPLETE", "info", "sensor_replay_complete",
        "Sanitized trace replay completed."),
    SensorReasonCode(
        "SENSOR_FEED_READY", "info", "sensor_feed_ready",
        "Downstream feed was generated."),
    SensorReasonCode(
        "SENSOR_PROOF_VALID", "info", "sensor_proof_valid",
        "Sensor proof verified successfully."),
    SensorReasonCode(
        "SENSOR_PROOF_INVALID", "critical", "sensor_proof_invalid",
        "Sensor proof failed verification."),
)

_BY_CODE = {r.code: r for r in SENSOR_REASON_CODES}


def reason(code: str) -> SensorReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "sensor_event_rejected_privacy"


_RISK_RANK: dict[str, int] = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_risk_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b != "unknown"]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])
