"""Routing decision engine (Phase 7).

Decides where a source-free finding should go and whether routing is allowed, given the finding,
routing evidence, destination profile, privacy status, and proof status. Privacy failures block all
routing. Missing evidence can suppress or require review. No live-export decision is made without a
dry-run or confirm — the decision only selects a destination and reports readiness.
"""

from __future__ import annotations

from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.profiles import get_profile
from codetrials.evidence_router.reasons import risk_rank

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def decide_route(
    finding: object,
    profile_name: str,
    *,
    evidence: object = None,
    privacy_status: str = "passed",
    label: str = "local_demo",
) -> dict[str, object]:
    """Produce a source-free routing decision for a finding + destination profile."""
    profile = get_profile(profile_name)
    severity = _get(finding, "severity_bucket", "none")
    proof_status = _get(finding, "proof_status_bucket", "unknown")
    finding_category = _get(finding, "finding_category", "unknown_finding")
    coverage = _get(evidence, "coverage_bucket", "none") if evidence is not None else "unknown"

    state, reason_code = _decide_state(
        profile_name, profile is not None, severity, proof_status,
        finding_category, privacy_status, coverage, evidence is not None)

    decision: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "destination_profile": profile_name,
        "destination_category": profile.category if profile else "generic_webhook",
        "route_state": state,
        "finding_hash": _get(finding, "finding_hash"),
        "severity_bucket": severity,
        "proof_status_bucket": proof_status,
        "privacy_status_bucket": privacy_status if privacy_status in (
            "passed", "failed", "unknown") else "unknown",
        "evidence_coverage_bucket": coverage,
        "routing_policy": _policy_for(finding_category, severity),
        "reason_codes": [reason_code],
        "reason_code": reason_code,
        "limitations": [
            "decision_selects_a_destination_and_reports_readiness_only",
            "no_live_export_without_dry_run_or_confirm",
        ],
    }
    decision["routing_evidence_hash"] = _get(evidence, "routing_evidence_hash") if (
        evidence is not None) else "unknown"
    decision["routing_decision_hash"] = hash_obj(
        {k: v for k, v in decision.items() if k != "routing_decision_hash"})
    return decision


def _decide_state(
    profile_name: str, profile_exists: bool, severity: str, proof_status: str,
    finding_category: str, privacy_status: str, coverage: str, has_evidence: bool,
) -> tuple[str, str]:
    if privacy_status == "failed":
        return "route_blocked_by_privacy", "ROUTER_PRIVACY_VIOLATION"
    if not profile_exists:
        return "route_insufficient_evidence", "ROUTER_PROFILE_INVALID"
    if proof_status == "invalid" or finding_category == "proof_failure":
        # Proof failures route to security review regardless of destination.
        return "route_requires_review", "ROUTER_DECISION_READY"
    if has_evidence and coverage == "none":
        return "route_suppressed", "ROUTER_DECISION_SUPPRESSED"
    if not has_evidence:
        return "route_requires_review", "ROUTER_EVIDENCE_MISSING"
    if risk_rank(severity) >= risk_rank("high"):
        return "route_ready", "ROUTER_DECISION_READY"
    if severity in ("none", "low"):
        return "route_suppressed", "ROUTER_DECISION_SUPPRESSED"
    return "route_ready", "ROUTER_DECISION_READY"


def _policy_for(finding_category: str, severity: str) -> str:
    if finding_category == "proof_failure":
        return "proof_failure_to_security_review"
    if risk_rank(severity) >= risk_rank("high"):
        return "critical_to_security_alert"
    if finding_category in (
            "agentic_change_without_proof", "control_failure", "slo_breach",
            "stale_authorization", "overbroad_credential"):
        return "remediation_to_ticket"
    return "informational_to_digest"


def validate_decision(decision: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(decision, dict):
        return {"valid": False, "errors": ["decision is not a mapping"],
                "reason_code": "ROUTER_DECISION_READY"}
    data = cast("dict[str, object]", decision)
    for field in ("route_state", "destination_profile", "routing_decision_hash"):
        if not data.get(field):
            errors.append(f"missing {field}")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": (
            "ROUTER_PRIVACY_VIOLATION" if forbidden else "ROUTER_DECISION_READY"),
    }


def explain_decision(decision: object) -> str:
    if not isinstance(decision, dict):
        return "Routing decision: unknown."
    data = cast("dict[str, object]", decision)
    return (
        f"Routing decision [{data.get('destination_profile', 'unknown')} / "
        f"{data.get('destination_category', 'unknown')}]: {data.get('route_state', 'unknown')} "
        f"(policy {data.get('routing_policy', 'unknown')}, "
        f"severity {data.get('severity_bucket', 'unknown')}, "
        f"proof {data.get('proof_status_bucket', 'unknown')}). "
        "Privacy failures block all routing; no live export without dry-run or confirm."
    )
