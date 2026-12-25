"""Unified Console decision states and canonical vocabularies (v2.9).

The console does not introduce a new access/detection taxonomy — it reuses every other area's reason
codes. This module adds the console lifecycle states, the five primary areas, and the ``CONSOLE_*``
reason codes. Public-safe: codes, categories, and buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Console lifecycle and decision states.
CONSOLE_STATES: tuple[str, ...] = (
    "console_ready",
    "console_state_valid",
    "console_state_invalid",
    "console_setup_ready",
    "console_setup_incomplete",
    "console_sessions_available",
    "console_sessions_missing",
    "console_incidents_available",
    "console_incidents_missing",
    "console_trust_ready",
    "console_trust_incomplete",
    "console_evidence_ready",
    "console_evidence_incomplete",
    "console_proofs_valid",
    "console_proofs_invalid",
    "console_demo_ready",
    "console_report_ready",
)

# The five primary console areas.
CONSOLE_AREAS: tuple[str, ...] = ("setup", "sessions", "incidents", "trust", "evidence")

# Source systems the console summarizes.
CONSOLE_SOURCES: tuple[str, ...] = (
    "sensor", "pilot", "adr", "trust", "gateway", "redteam", "enterprise", "skillchain",
    "workgraph", "agentops",
)

# Recommended next-action categories.
ACTION_CATEGORIES: tuple[str, ...] = (
    "complete_setup",
    "fix_privacy_rejection",
    "review_high_risk_session",
    "investigate_incident",
    "verify_proof",
    "generate_trust_report",
    "run_replay",
    "refresh_adr",
    "refresh_trust",
    "export_security_package",
    "prepare_demo",
)

# Setup component statuses.
SETUP_STATUSES: tuple[str, ...] = ("healthy", "warning", "missing")

# Demo-state scenarios.
DEMO_SCENARIOS: tuple[str, ...] = (
    "github-mcp-ci-agent-trace",
    "risky-agent-session",
    "trust-governance-review",
    "privacy-rejection",
    "proof-tamper",
)

# Buckets (never numeric precision).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SEVERITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SCORE_BUCKETS: tuple[str, ...] = ("high", "medium", "low", "unknown")
COVERAGE_BUCKETS: tuple[str, ...] = ("high", "medium", "low", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
PROOF_STATUSES: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")


@dataclass(frozen=True, slots=True)
class ConsoleReasonCode:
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


CONSOLE_REASON_CODES: tuple[ConsoleReasonCode, ...] = (
    ConsoleReasonCode(
        "CONSOLE_STATE_VALID", "info", "console_state_valid",
        "Unified console state is valid."),
    ConsoleReasonCode(
        "CONSOLE_STATE_INVALID", "critical", "console_state_invalid",
        "Unified console state failed validation."),
    ConsoleReasonCode(
        "CONSOLE_SETUP_INCOMPLETE", "medium", "console_setup_incomplete",
        "One or more setup components are missing or unhealthy."),
    ConsoleReasonCode(
        "CONSOLE_SESSIONS_AVAILABLE", "info", "console_sessions_available",
        "Agent session telemetry is available for display."),
    ConsoleReasonCode(
        "CONSOLE_INCIDENTS_AVAILABLE", "info", "console_incidents_available",
        "ADR incident data is available for display."),
    ConsoleReasonCode(
        "CONSOLE_TRUST_READY", "info", "console_trust_ready",
        "Trust Center evidence is available for display."),
    ConsoleReasonCode(
        "CONSOLE_EVIDENCE_READY", "info", "console_evidence_ready",
        "Evidence and proof data is available for display."),
    ConsoleReasonCode(
        "CONSOLE_PROOFS_VALID", "info", "console_proofs_valid",
        "Linked proofs verified successfully."),
    ConsoleReasonCode(
        "CONSOLE_PROOFS_INVALID", "critical", "console_proofs_invalid",
        "One or more linked proofs failed verification."),
    ConsoleReasonCode(
        "CONSOLE_DEMO_READY", "info", "console_demo_ready",
        "Console demo package is ready."),
)

_BY_CODE = {r.code: r for r in CONSOLE_REASON_CODES}


def reason(code: str) -> ConsoleReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "console_state_invalid"


_RISK_RANK: dict[str, int] = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_risk_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b != "unknown"]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])
