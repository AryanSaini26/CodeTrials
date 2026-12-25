"""AI Software Bill of Materials for agent-generated changes.

A premium enterprise artifact describing exactly what an agent did in a runtime
session: identity, intent, files/categories changed, commands, network/tool
calls, policy decisions, approvals, and an evidence-manifest hash. Secrets, raw
logs, and raw hidden-test output are excluded by default.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from codetrials.control_plane.attestation import evidence_manifest_sha256
from codetrials.db import RunRepository

AI_SBOM_VERSION = "ai-sbom/1.0"
AISBOMFormat = Literal["json", "markdown", "cyclonedx-extension"]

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
    ci_modified = sum(1 for a in actions if a["action_type"] == "modify_ci")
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
        "schema_version": "1.0",
        "kind": "codetrials.ai_sbom",
        "agent": {
            "name": session.agent_name,
            "vendor": "unknown",
            "version": session.agent_version,
            "model": "unknown",
        },
        "runtime_session_id": session.id,
        "repo_id": session.repo_id,
        "intent_hash": _hash_text(str(intent.get("summary") or session.raw_intent)),
        "policy_proof_hash": None,
        "acv_package_hash": None,
        "task_intent": intent.get("summary") or session.raw_intent,
        "ai_generated_files_touched": {
            "count": files_changed,
            "paths_redacted": True,
        },
        "sensitive_categories_touched": _sensitive_categories(actions),
        "files_changed": files_changed,
        "tests_changed": tests_changed,
        "tests_modified": tests_changed,
        "dependencies_changed": deps_changed,
        "ci_modified": ci_modified,
        "commands_run": commands,
        "command_categories": _action_counts(actions, _COMMAND_ACTIONS),
        "network_calls": network,
        "network_categories": {"network_request": network} if network else {},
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
    sensitive_categories = ", ".join(
        cast("list[str]", p["sensitive_categories_touched"])
    ) or "none"
    return (
        f"# AI-SBOM — {agent.get('name')}\n\n"
        f"- Runtime session: `{p['runtime_session_id']}`\n"
        f"- Schema: `{p['schema']}`\n"
        f"- Task intent: {p['task_intent']}\n"
        f"- Files changed: {p['files_changed']} (tests {p['tests_changed']}, "
        f"deps {p['dependencies_changed']}, CI {p.get('ci_modified', 0)})\n"
        f"- Sensitive categories: {sensitive_categories}\n"
        f"- Commands: {p['commands_run']} · Network: {p['network_calls']} · "
        f"Tool calls: {p['tool_calls']}\n"
        f"- Policy decisions: {p['policy_decisions']}\n"
        f"- Approvals: {p['approvals']}\n"
        f"- Evidence manifest: `{sbom.evidence_manifest_sha256[:16]}`\n\n"
        f"{p['note']}\n"
    )


def ai_sbom_cyclonedx_extension(sbom: AISBOM) -> str:
    """Return a CycloneDX-inspired extension document."""
    p = sbom.payload
    agent = cast("dict[str, object]", p["agent"])
    payload = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6-extension",
        "serialNumber": f"urn:uuid:{sbom.session_id}",
        "metadata": {
            "component": {
                "type": "application",
                "name": str(p["repo_id"]),
            },
            "tools": [
                {
                    "vendor": "CodeTrials",
                    "name": "AI-SBOM",
                    "version": AI_SBOM_VERSION,
                }
            ],
        },
        "components": [
            {
                "type": "machine-learning-model",
                "name": str(agent.get("name") or sbom.agent_name),
                "version": str(agent.get("version") or "unknown"),
                "properties": [
                    {"name": "codetrials:runtime_session_id", "value": sbom.session_id},
                    {
                        "name": "codetrials:evidence_manifest_sha256",
                        "value": sbom.evidence_manifest_sha256,
                    },
                ],
            }
        ],
        "properties": [
            {"name": "codetrials:schema", "value": AI_SBOM_VERSION},
            {"name": "codetrials:files_changed", "value": str(p["files_changed"])},
            {"name": "codetrials:tests_modified", "value": str(p["tests_modified"])},
            {"name": "codetrials:dependencies_changed", "value": str(p["dependencies_changed"])},
            {"name": "codetrials:ci_modified", "value": str(p["ci_modified"])},
            {"name": "codetrials:approvals", "value": str(p["approvals"])},
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def explain_ai_sbom(path: Path) -> tuple[str, ...]:
    """Return a concise human explanation of an AI-SBOM file."""
    payload = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    agent = payload.get("agent", {})
    agent_name = (
        cast("dict[str, object]", agent).get("name")
        if isinstance(agent, dict)
        else payload.get("agent_name")
    )
    categories = payload.get("sensitive_categories_touched", [])
    category_text = (
        ", ".join(cast("list[str]", categories))
        if isinstance(categories, list)
        else "unknown"
    )
    return (
        f"AI-SBOM schema: {payload.get('schema', 'unknown')}",
        f"Agent: {agent_name or 'unknown'}",
        f"Runtime session: {payload.get('runtime_session_id', 'unknown')}",
        f"Files changed: {payload.get('files_changed', 'unknown')}",
        f"Tests modified: {payload.get('tests_modified', payload.get('tests_changed', 'unknown'))}",
        f"Dependencies changed: {payload.get('dependencies_changed', 'unknown')}",
        f"CI modified: {payload.get('ci_modified', 'unknown')}",
        f"Sensitive categories: {category_text or 'none'}",
        f"Evidence manifest: {payload.get('evidence_manifest_sha256', 'missing')}",
    )


def write_ai_sbom(sbom: AISBOM, path: Path, *, fmt: AISBOMFormat | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    actual = fmt or ("markdown" if path.suffix == ".md" else "json")
    if actual == "markdown":
        path.write_text(ai_sbom_markdown(sbom), encoding="utf-8")
    elif actual == "cyclonedx-extension":
        path.write_text(ai_sbom_cyclonedx_extension(sbom), encoding="utf-8")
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


def _hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _action_counts(
    actions: list[dict[str, object]], categories: set[str]
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for action in actions:
        action_type = str(action["action_type"])
        if action_type in categories:
            counts[action_type] = counts.get(action_type, 0) + 1
    return counts


def _sensitive_categories(actions: list[dict[str, object]]) -> list[str]:
    categories: set[str] = set()
    for action in actions:
        action_type = str(action["action_type"])
        if action_type == "modify_test":
            categories.add("tests")
        elif action_type == "modify_ci":
            categories.add("ci")
        elif action_type in {"modify_dependency", "install_dependency"}:
            categories.add("dependencies")
        elif action_type == "network_request":
            categories.add("network")
        elif action_type in _FILE_ACTIONS:
            categories.add("source")
    return sorted(categories)
