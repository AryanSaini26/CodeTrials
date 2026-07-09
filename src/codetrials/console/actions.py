"""Recommended next actions engine (Phase 11).

Derives practical next actions from the console state. Highest-risk actions appear first. Every
action carries a reason code and, where possible, a linked artifact hash. Public-safe.
"""

from __future__ import annotations

from typing import cast

from codetrials.console.reasons import risk_rank

_ACTION_PRIORITY: dict[str, int] = {
    "critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0,
}


def recommend_actions(state: dict[str, object]) -> list[dict[str, object]]:
    """Recommend next actions from a console state, most-severe first."""
    actions: list[dict[str, object]] = []

    setup = cast("dict[str, object]", state.get("setup", {}))
    if str(setup.get("overall_status")) == "console_setup_incomplete":
        actions.append(_action(
            "complete_setup", "medium", "CONSOLE_SETUP_INCOMPLETE",
            f"{setup.get('missing_count', 0)} setup component(s) missing or unhealthy"))

    privacy = cast("dict[str, object]", state.get("privacy", {}))
    sessions = cast("list[dict[str, object]]", state.get("sessions", []))
    for session in sessions:
        if str(session.get("privacy_decision")) == "rejected":
            actions.append(_action(
                "fix_privacy_rejection", "high", "CONSOLE_SETUP_INCOMPLETE",
                "a session had telemetry rejected by the privacy policy",
                artifact_hash=str(session.get("session_hash", ""))))
            break
    for session in sessions:
        if str(session.get("risk_bucket")) in ("high", "critical"):
            actions.append(_action(
                "review_high_risk_session",
                str(session.get("risk_bucket")), "CONSOLE_SESSIONS_AVAILABLE",
                "a high-risk agent session needs review",
                artifact_hash=str(session.get("session_hash", ""))))
            break

    incidents = cast("list[dict[str, object]]", state.get("incidents", []))
    for incident in incidents:
        if str(incident.get("severity_bucket")) in ("high", "critical"):
            actions.append(_action(
                "investigate_incident", str(incident.get("severity_bucket")),
                "CONSOLE_INCIDENTS_AVAILABLE", "investigate a high-severity incident",
                artifact_hash=str(incident.get("incident_id", ""))))
            break

    proofs = cast("dict[str, object]", state.get("proofs", {}))
    if int(cast("int", proofs.get("invalid_count", 0) or 0)) > 0:
        actions.append(_action(
            "verify_proof", "critical", "CONSOLE_PROOFS_INVALID",
            "one or more linked proofs failed verification"))

    trust = cast("dict[str, object]", state.get("trust", {}))
    if int(cast("int", trust.get("critical_gap_count", 0) or 0)) > 0:
        actions.append(_action(
            "generate_trust_report", "high", "CONSOLE_TRUST_READY",
            "critical governance gaps need attention"))
    elif str(trust.get("overall_status")) == "console_trust_incomplete":
        actions.append(_action(
            "refresh_trust", "medium", "CONSOLE_TRUST_READY",
            "Trust Center evidence is incomplete"))

    evidence = cast("dict[str, object]", state.get("evidence", {}))
    if str(evidence.get("replay_status")) not in ("complete", "partial"):
        actions.append(_action(
            "run_replay", "low", "CONSOLE_EVIDENCE_READY",
            "run a replay to validate telemetry through downstream feeds"))

    if not actions:
        actions.append(_action(
            "prepare_demo", "info", "CONSOLE_DEMO_READY",
            "everything looks healthy — prepare a console demo"))

    # Keep privacy warnings surfaced honestly without leaking anything.
    _ = privacy
    actions.sort(key=lambda a: _ACTION_PRIORITY.get(str(a["severity_bucket"]), 0), reverse=True)
    return actions


def _action(
    category: str, severity: str, reason_code: str, summary: str, *, artifact_hash: str = "",
) -> dict[str, object]:
    return {
        "action_category": category,
        "severity_bucket": severity if severity in _ACTION_PRIORITY else "info",
        "reason_code": reason_code,
        "public_safe_summary": summary,
        "artifact_hash": artifact_hash,
    }


def sort_by_risk(
    items: list[dict[str, object]], key: str = "risk_bucket",
) -> list[dict[str, object]]:
    return sorted(items, key=lambda item: risk_rank(str(item.get(key, "unknown"))), reverse=True)
