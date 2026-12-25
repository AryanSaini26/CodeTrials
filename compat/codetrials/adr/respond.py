"""Confirm-gated ADR response executor (Phase 24).

Executes a response plan safely. Dry-run is the default; mutation requires ``--confirm``. Mutating
actions are routed to the **existing** actuators (Gateway, Skillchain, WorkGraph, Release Assurance)
— ADR never writes its own enforcement. In fixture/local mode no real system is mutated; the
executor records what *would* happen. Partial failures and missing permissions are recorded
honestly.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import hash_obj, make_id
from codetrials.adr.reasons import is_mutating

SCHEMA_VERSION = "1.0"

# Response action -> the existing system that would perform it (reuse, never rebuild).
ACTUATORS: dict[str, str] = {
    "revoke_credential": "gateway.credentials",
    "quarantine_tool": "gateway.enforcement",
    "quarantine_server": "gateway.enforcement",
    "suspend_agent": "gateway.enforcement",
    "kill_session": "gateway.enforcement",
    "block_tool_call": "gateway.policy",
    "create_policy_patch": "gateway.policy",
    "create_skillchain_advisory": "skillchain.advisory",
    "create_redteam_scenario": "redteam.catalog",
    "require_workgraph_human_review": "workgraph.requirement",
    "require_release_gate": "release_assurance.gate",
    "export_soc_alert": "adr.export",
    "open_incident": "adr.incidents",
    "watch_session": "adr.internal",
    "warn_owner": "adr.internal",
    "require_approval": "adr.internal",
    "collect_more_evidence": "adr.internal",
    "no_action": "adr.internal",
}


def execute_response(
    plan: dict[str, object],
    *,
    confirm: bool = False,
    permitted: set[str] | None = None,
    failing: set[str] | None = None,
) -> dict[str, object]:
    """Execute a response plan.

    ``confirm=False`` (default) is a dry-run: nothing mutates. ``permitted`` optionally restricts
    which actions the caller is authorized to run (others are recorded as blocked/missing
    permission). ``failing`` optionally marks actions that fail at the actuator (partial failure).
    """
    failing = failing or set()
    actions = cast("list[dict[str, object]]", plan.get("recommended_actions", []) or [])
    results: list[dict[str, object]] = []
    applied = 0
    blocked = 0
    failed = 0
    for entry in actions:
        action = str(entry.get("action"))
        actuator = ACTUATORS.get(action, "adr.internal")
        mutating = is_mutating(action)
        if not confirm:
            status, reason = "dry_run", "dry-run: no action taken"
        elif permitted is not None and action not in permitted and mutating:
            status, reason = "blocked", "missing permission for actuator"
            blocked += 1
        elif action in failing:
            status, reason = "failed", "actuator reported failure"
            failed += 1
        elif mutating:
            status, reason = "applied", f"routed to {actuator} (fixture mode, non-destructive)"
            applied += 1
        else:
            status, reason = "applied", f"non-mutating action via {actuator}"
            applied += 1
        results.append({
            "action": action,
            "actuator": actuator,
            "status": status,
            "reason": reason,
            "requires_confirmation": mutating,
        })

    if not confirm:
        state = "incident_response_dry_run"
    elif failed or blocked:
        state = "incident_response_planned"
    else:
        state = "incident_response_applied"
    artifact: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_response_result",
        "response_plan_id": plan.get("response_plan_id"),
        "incident_id": plan.get("incident_id"),
        "confirmed": confirm,
        "state": state,
        "action_count": len(results),
        "applied_count": applied,
        "blocked_count": blocked,
        "failed_count": failed,
        "partial_failure": bool(failed or blocked) and applied > 0,
        "results": results,
    }
    artifact["result_hash"] = hash_obj(results)
    artifact["response_result_id"] = make_id("ctadrres", artifact["result_hash"])
    return artifact


def explain_result(result: dict[str, object]) -> dict[str, object]:
    results = cast("list[dict[str, object]]", result.get("results", []) or [])
    by_status: dict[str, int] = {}
    for entry in results:
        status = str(entry.get("status"))
        by_status[status] = by_status.get(status, 0) + 1
    return {
        "incident_id": result.get("incident_id"),
        "state": result.get("state"),
        "confirmed": result.get("confirmed"),
        "by_status": by_status,
        "partial_failure": result.get("partial_failure"),
    }
