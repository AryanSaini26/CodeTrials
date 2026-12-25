"""Agentic change policy engine (Phase 7).

Evaluates whether an AI-agent-authored change has enough evidence to approve, review, block, or mark
insufficient. Deterministic and bucket-based — no fake precision. Missing evidence leads to
``insufficient_evidence``; high-risk combinations require review or block.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.change.common import find_forbidden_keys
from codetrials.change.reasons import RECOMMENDATION_TO_STATE

POLICY_VERSION = "1.0"

POLICY_DIMENSIONS: tuple[str, ...] = (
    "change_record_valid",
    "scanner_evidence_status",
    "agentic_context_status",
    "mcp_tool_risk",
    "gateway_decision",
    "adr_detection",
    "trust_gap",
    "coactive_conflict_risk",
    "ci_status",
    "proof_status",
)


def default_template() -> str:
    """Return the default change assurance policy YAML."""
    return (
        "# CodeTrials agentic change assurance policy\n"
        f"policy_version: '{POLICY_VERSION}'\n"
        "# Buckets that block a change until fixed.\n"
        "block_on:\n"
        "  scanner_failed_severity: [high, critical]\n"
        "  adr_detection: [critical]\n"
        "# Buckets that require human review.\n"
        "review_on:\n"
        "  mcp_tool_risk: [high, critical]\n"
        "  gateway_decision: [approval_required, block, quarantine, kill_session]\n"
        "  trust_gap: [critical]\n"
        "  coactive_conflict_risk: [high, critical]\n"
        "  ci_status: [failed]\n"
        "  scanner_status: [warning]\n"
        "# Evidence required to approve.\n"
        "require_for_approval:\n"
        "  scanner_evidence: true\n"
        "  agentic_context: true\n"
    )


def validate_template(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    if str(data.get("policy_version")) != POLICY_VERSION:
        errors.append(f"policy_version must be {POLICY_VERSION}")
    for key in ("block_on", "review_on", "require_for_approval"):
        if not isinstance(data.get(key), dict):
            errors.append(f"missing {key} mapping")
    return (not errors), errors


def _get(d: object, *keys: str, default: str = "unknown") -> str:
    node: object = d
    for key in keys:
        if isinstance(node, dict):
            node = cast("dict[str, object]", node).get(key)
        else:
            return default
    return str(node) if node is not None else default


def evaluate_policy(
    record: dict[str, object] | None,
    scanner: dict[str, object] | None,
    context: dict[str, object] | None,
    conflicts: dict[str, object] | None,
) -> dict[str, object]:
    """Evaluate the assurance policy over the four evidence artifacts."""
    from codetrials.change.record import validate_record

    record_valid = bool(validate_record(record)["valid"]) if record else False
    scanner_missing = scanner is None or bool(scanner.get("missing"))
    scanner_status = _get(scanner, "overall_status_bucket") if scanner else "missing"
    scanner_severity = _get(scanner, "highest_severity_bucket") if scanner else "unknown"
    context_missing = context is None or int(
        cast("int", (context or {}).get("linked_area_count", 0)) or 0) == 0
    mcp_risk = _get(context, "mcp_posture_bucket")
    gateway = _get(context, "gateway_decision_bucket")
    adr = _get(context, "adr_detection_bucket")
    trust_gap = _get(context, "trust_gap_bucket")
    conflict_risk = _get(conflicts, "overall_conflict_risk_bucket") if conflicts else "low"
    ci_status = _get(record, "ci_status_bucket") if record else "unknown"

    dimensions: dict[str, object] = {
        "change_record_valid": record_valid,
        "scanner_evidence_status": scanner_status,
        "agentic_context_status": "missing" if context_missing else "linked",
        "mcp_tool_risk": mcp_risk,
        "gateway_decision": gateway,
        "adr_detection": adr,
        "trust_gap": trust_gap,
        "coactive_conflict_risk": conflict_risk,
        "ci_status": ci_status,
        "proof_status": "pending",
    }

    reasons: list[str] = []
    blocking = _blocking_signals(scanner_status, scanner_severity, adr)
    insufficient = _insufficient_signals(record_valid, scanner_missing, context_missing)
    review = _review_signals(mcp_risk, gateway, trust_gap, conflict_risk, ci_status, scanner_status)

    if blocking:
        recommendation = "block_until_fixed"
        reasons.append("CHANGE_POLICY_BLOCKED")
    elif insufficient:
        recommendation = "insufficient_evidence"
        reasons.append("CHANGE_POLICY_INSUFFICIENT_EVIDENCE")
    elif review:
        recommendation = "require_human_review"
        reasons.append("CHANGE_POLICY_REVIEW_REQUIRED")
    else:
        recommendation = "approve_with_evidence"
        reasons.append("CHANGE_POLICY_APPROVED")

    confidence = "low" if insufficient else ("medium" if review or blocking else "high")
    result: dict[str, object] = {
        "policy_version": POLICY_VERSION,
        "recommendation": recommendation,
        "decision_state": RECOMMENDATION_TO_STATE[recommendation],
        "dimensions": dimensions,
        "blocking_signals": blocking,
        "review_signals": review,
        "insufficient_reasons": insufficient,
        "confidence_bucket": confidence,
        "reason_codes": reasons,
        "state": RECOMMENDATION_TO_STATE[recommendation],
    }
    if find_forbidden_keys(result):
        result["reason_codes"] = ["CHANGE_PRIVACY_VIOLATION"]
    return result


def _blocking_signals(status: str, severity: str, adr: str) -> list[str]:
    signals: list[str] = []
    if status == "failed" and severity in ("high", "critical"):
        signals.append("scanner_failed_high_severity")
    if adr == "critical":
        signals.append("adr_critical_incident")
    return signals


def _insufficient_signals(record_valid: bool, scanner_missing: bool, context_missing: bool,
                          ) -> list[str]:
    signals: list[str] = []
    if not record_valid:
        signals.append("change_record_invalid")
    if scanner_missing:
        signals.append("scanner_evidence_missing")
    if context_missing:
        signals.append("agentic_context_missing")
    return signals


def _review_signals(mcp: str, gateway: str, trust_gap: str, conflict: str, ci: str, scanner: str,
                    ) -> list[str]:
    signals: list[str] = []
    if mcp in ("high", "critical"):
        signals.append("mcp_tool_risk")
    if gateway in ("approval_required", "block", "quarantine", "kill_session"):
        signals.append("gateway_decision")
    if trust_gap == "critical":
        signals.append("trust_gap")
    if conflict in ("high", "critical"):
        signals.append("coactive_conflict_risk")
    if ci == "failed":
        signals.append("ci_failed")
    if scanner == "warning":
        signals.append("scanner_warning")
    return signals


def explain_policy(result: object) -> str:
    if not isinstance(result, dict):
        return "Policy: unknown."
    data = cast("dict[str, object]", result)
    return (
        f"Policy recommendation: {data.get('recommendation', 'unknown')} "
        f"({data.get('decision_state', 'unknown')}); confidence "
        f"{data.get('confidence_bucket', 'unknown')}. "
        f"blocking={data.get('blocking_signals', [])}, review={data.get('review_signals', [])}, "
        f"insufficient={data.get('insufficient_reasons', [])}. Deterministic, bucket-based."
    )
