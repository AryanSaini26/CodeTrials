"""AI Software Bill of Materials for agent-generated changes.

A premium enterprise artifact describing exactly what an agent did in a runtime
session: identity, intent, files/categories changed, commands, network/tool
calls, policy decisions, approvals, and an evidence-manifest hash. Secrets, raw
logs, and raw hidden-test output are excluded by default.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.control_plane.attestation import evidence_manifest_sha256
from codetrials.db import RunRepository

AI_SBOM_VERSION = "ai-sbom/0.1"

_FILE_ACTIONS = {"write_file", "delete_file", "move_file", "modify_test", "modify_ci",
                 "modify_dependency"}
_COMMAND_ACTIONS = {"run_command", "git_commit", "git_push", "install_dependency"}


class AISBOMError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class AISBOM:
    schema: str
    session_id: str
    agent_name: str
    payload: dict[str, object]
    evidence_manifest_sha256: str


def _session_actions(history: RunRepository, session_id: str) -> list[dict[str, object]]:
    actions: list[dict[str, object]] = []
    for entry in history.list_runtime_actions(session_id):
        decisions = [
            {"decision": d.decision, "reason_code": d.reason_code} for d in entry.decisions
        ]
        actions.append(
            {
                "sequence": entry.action.sequence_number,
                "action_type": entry.action.action_type,
                "status": entry.action.status,
                "decisions": decisions,
            }
        )
    return actions


def generate_ai_sbom(history: RunRepository, session_id: str) -> AISBOM:
    session = history.get_runtime_session(session_id)
    if session is None:
        raise AISBOMError(f"unknown runtime session: {session_id}")
    actions = _session_actions(history, session_id)
    manifest_hash = evidence_manifest_sha256(actions)

    files_changed = sum(1 for a in actions if a["action_type"] in _FILE_ACTIONS)
    tests_changed = sum(1 for a in actions if a["action_type"] == "modify_test")
    deps_changed = sum(
        1 for a in actions if a["action_type"] in ("modify_dependency", "install_dependency")
    )
    commands = sum(1 for a in actions if a["action_type"] in _COMMAND_ACTIONS)
    network = sum(1 for a in actions if a["action_type"] == "network_request")
    tool_calls = sum(1 for a in actions if a["action_type"] == "tool_call")
    decisions: dict[str, int] = {}
    approvals = 0
    for action in actions:
        for decision in cast("list[dict[str, object]]", action["decisions"]):
            key = str(decision["decision"])
            decisions[key] = decisions.get(key, 0) + 1
            if key == "require_approval":
                approvals += 1

    intent: dict[str, object] = {}
    try:
        intent = cast("dict[str, object]", json.loads(session.normalized_intent_json))
    except (json.JSONDecodeError, ValueError):
        intent = {}

    payload: dict[str, object] = {
        "schema": AI_SBOM_VERSION,
        "agent": {
            "name": session.agent_name,
            "version": session.agent_version,
        },
        "runtime_session_id": session.id,
        "repo_id": session.repo_id,
        "task_intent": intent.get("summary") or session.raw_intent,
        "files_changed": files_changed,
        "tests_changed": tests_changed,
        "dependencies_changed": deps_changed,
        "commands_run": commands,
        "network_calls": network,
        "tool_calls": tool_calls,
        "policy_decisions": decisions,
        "approvals": approvals,
        "action_count": len(actions),
        "evidence_manifest_sha256": manifest_hash,
        "note": "Secrets, raw logs, and raw hidden-test output are excluded by default.",
    }
    return AISBOM(
        schema=AI_SBOM_VERSION,
        session_id=session.id,
        agent_name=session.agent_name,
        payload=payload,
        evidence_manifest_sha256=manifest_hash,
    )


def ai_sbom_json(sbom: AISBOM) -> str:
    return json.dumps(sbom.payload, indent=2, sort_keys=True) + "\n"


def ai_sbom_markdown(sbom: AISBOM) -> str:
    p = sbom.payload
    agent = cast("dict[str, object]", p["agent"])
    return (
        f"# AI-SBOM — {agent.get('name')}\n\n"
        f"- Runtime session: `{p['runtime_session_id']}`\n"
        f"- Task intent: {p['task_intent']}\n"
        f"- Files changed: {p['files_changed']} (tests {p['tests_changed']}, "
        f"deps {p['dependencies_changed']})\n"
        f"- Commands: {p['commands_run']} · Network: {p['network_calls']} · "
        f"Tool calls: {p['tool_calls']}\n"
        f"- Policy decisions: {p['policy_decisions']}\n"
        f"- Approvals: {p['approvals']}\n"
        f"- Evidence manifest: `{sbom.evidence_manifest_sha256[:16]}`\n\n"
        f"{p['note']}\n"
    )


def write_ai_sbom(sbom: AISBOM, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".md":
        path.write_text(ai_sbom_markdown(sbom), encoding="utf-8")
    else:
        path.write_text(ai_sbom_json(sbom), encoding="utf-8")
    return path


def verify_ai_sbom(history: RunRepository, path: Path) -> bool:
    """Recompute the evidence manifest from history and compare to the AI-SBOM."""
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    session_id = str(raw.get("runtime_session_id", ""))
    claimed = str(raw.get("evidence_manifest_sha256", ""))
    if not session_id or history.get_runtime_session(session_id) is None:
        return False
    actual = evidence_manifest_sha256(_session_actions(history, session_id))
    return bool(claimed) and claimed == actual
