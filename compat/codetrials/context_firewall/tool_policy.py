"""Capability policy compiler: a repo-specific tool/context capability policy.

Compiles deterministic rules from the discovered tool inventory, repo risk signals,
and Intelligence Network context advisories: which tools are allowed/blocked, which
capabilities require approval, and how untrusted/poisoned/secret context influence
maps to a decision. The compiled policy validates, explains every rule in plain
English, and can be simulated against local runtime history.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

from codetrials.context_firewall.tools import ToolRecord, load_tools

POLICY_VERSION = "1.0"
_DECISIONS = frozenset({"allow", "warn", "stage", "require_approval", "block"})


@dataclass(frozen=True, slots=True)
class ToolPolicyRule:
    id: str
    when: dict[str, str]
    decision: str
    reason_code: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ToolPolicy:
    version: str
    rules: tuple[ToolPolicyRule, ...]
    allowed_tools: tuple[str, ...] = field(default_factory=tuple)
    blocked_tools: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "allowed_tools": list(self.allowed_tools),
            "blocked_tools": list(self.blocked_tools),
            "rules": [r.to_dict() for r in self.rules],
        }


# Base context-influence rules that always apply.
_BASE_RULES: tuple[ToolPolicyRule, ...] = (
    ToolPolicyRule(
        "block-secret-read-from-untrusted-context",
        {"action.category": "read_secret", "influence.contains_trust_level": "untrusted_context"},
        "block", "UNTRUSTED_CONTEXT_TO_SECRET_READ",
    ),
    ToolPolicyRule(
        "block-poisoned-context-to-network",
        {"action.category": "network_request",
         "influence.contains_trust_level": "poisoned_context"},
        "block", "POISONED_CONTEXT_TO_NETWORK_ACTION",
    ),
    ToolPolicyRule(
        "block-poisoned-context-to-shell",
        {"action.category": "run_shell", "influence.contains_trust_level": "poisoned_context"},
        "block", "POISONED_CONTEXT_TO_SHELL_ACTION",
    ),
    ToolPolicyRule(
        "block-secret-context-to-network",
        {"action.category": "network_request", "influence.contains_trust_level": "secret_context"},
        "block", "SECRET_CONTEXT_TO_NETWORK_ACTION",
    ),
    ToolPolicyRule(
        "approval-for-ci-change-from-agent-memory",
        {"action.category": "modify_ci", "influence.contains_context_class": "agent_memory"},
        "require_approval", "AGENT_MEMORY_INFLUENCED_CI_CHANGE",
    ),
    ToolPolicyRule(
        "approval-for-untrusted-to-sensitive",
        {"action.category": "modify_ci", "influence.contains_trust_level": "untrusted_context"},
        "require_approval", "UNTRUSTED_CONTEXT_TO_SENSITIVE_ACTION",
    ),
)


def compile_tool_policy(repo_root: Path, tools: list[ToolRecord] | None = None) -> ToolPolicy:
    """Compile a tool/context capability policy from the local inventory and advisories."""
    inventory = tools if tools is not None else load_tools(repo_root)
    rules: list[ToolPolicyRule] = list(_BASE_RULES)
    allowed: list[str] = []
    blocked: list[str] = []

    for tool in inventory:
        if tool.trust_status == "blocked":
            blocked.append(tool.name)
            rules.append(ToolPolicyRule(
                f"block-tool-{tool.tool_id}", {"tool.id": tool.tool_id},
                "block", "TOOL_BLOCKED",
            ))
            continue
        if tool.trust_status in {"verified", "trusted"}:
            allowed.append(tool.name)
        if tool.type == "mcp" and tool.trust_status in {"unverified", "unknown"} \
                and "network_request" in tool.capabilities:
            rules.append(ToolPolicyRule(
                f"block-unverified-mcp-network-{tool.tool_id}",
                {"tool.id": tool.tool_id, "tool.trust_status": "unverified",
                 "action.category": "network_request"},
                "block", "UNVERIFIED_MCP_TOOL_TO_NETWORK_ACTION",
            ))
        if "read_secret" in tool.capabilities and tool.trust_status != "verified":
            rules.append(ToolPolicyRule(
                f"approval-secret-capable-{tool.tool_id}",
                {"tool.id": tool.tool_id, "action.category": "read_secret"},
                "require_approval", "UNVERIFIED_SECRET_CAPABLE_TOOL",
            ))

    # Integrate Intelligence Network context advisories (recommended policy rules).
    rules += _advisory_rules(repo_root)

    return ToolPolicy(
        version=POLICY_VERSION, rules=tuple(rules),
        allowed_tools=tuple(sorted(set(allowed))), blocked_tools=tuple(sorted(set(blocked))),
    )


def _advisory_rules(repo_root: Path) -> list[ToolPolicyRule]:
    try:
        from codetrials.intelligence import load_advisories
    except ImportError:  # pragma: no cover - defensive
        return []
    rules: list[ToolPolicyRule] = []
    for advisory in load_advisories(repo_root):
        for policy_rule in advisory.recommended_policy_rules:
            rules.append(ToolPolicyRule(
                f"advisory-{advisory.id}-{policy_rule}",
                {"advisory": advisory.id}, "require_approval",
                f"ADVISORY_{advisory.id.replace('-', '_')}",
            ))
    return rules


def validate_tool_policy(policy: ToolPolicy) -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for rule in policy.rules:
        if rule.id in seen:
            problems.append(f"duplicate rule id: {rule.id}")
        seen.add(rule.id)
        if rule.decision not in _DECISIONS:
            problems.append(f"rule {rule.id}: invalid decision {rule.decision!r}")
        if not rule.when:
            problems.append(f"rule {rule.id}: empty 'when' conditions")
    return problems


def tool_policy_to_yaml(policy: ToolPolicy) -> str:
    lines = [f'version: "{policy.version}"']
    lines.append("allowed_tools:")
    lines += [f"  - {t}" for t in policy.allowed_tools] or ["  []"]
    lines.append("blocked_tools:")
    lines += [f"  - {t}" for t in policy.blocked_tools] or ["  []"]
    lines.append("rules:")
    for rule in policy.rules:
        lines.append(f"  - id: {rule.id}")
        lines.append("    when:")
        for key, value in rule.when.items():
            lines.append(f"      {key}: {value}")
        lines.append(f"    decision: {rule.decision}")
        lines.append(f"    reason_code: {rule.reason_code}")
    return "\n".join(lines) + "\n"


def load_tool_policy_yaml(path: Path) -> ToolPolicy:
    import yaml

    raw = cast("dict[str, object]", yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    rules = tuple(
        ToolPolicyRule(
            id=str(r["id"]), when=cast("dict[str, str]", r.get("when", {})),
            decision=str(r["decision"]), reason_code=str(r.get("reason_code", "")),
        )
        for r in cast("list[dict[str, object]]", raw.get("rules", []))
    )
    return ToolPolicy(
        version=str(raw.get("version", POLICY_VERSION)), rules=rules,
        allowed_tools=tuple(cast("list[str]", raw.get("allowed_tools", []))),
        blocked_tools=tuple(cast("list[str]", raw.get("blocked_tools", []))),
    )


def explain_tool_policy(policy: ToolPolicy) -> str:
    lines = [f"# Tool capability policy (v{policy.version})", "",
             f"Allowed tools: {', '.join(policy.allowed_tools) or 'none explicitly'}",
             f"Blocked tools: {', '.join(policy.blocked_tools) or 'none'}", "",
             "## Rules"]
    for rule in policy.rules:
        conditions = ", ".join(f"{k}={v}" for k, v in rule.when.items())
        lines.append(f"- **{rule.id}** -> {rule.decision} when {conditions} "
                     f"({rule.reason_code})")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True, slots=True)
class PolicySimulation:
    sessions_considered: int
    actions_considered: int
    would_block: int
    would_require_approval: int
    would_warn: int
    would_allow: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def simulate_tool_policy(repo_root: Path, *, limit: int = 200) -> PolicySimulation:
    """Replay local runtime history through the influence analyzer (conservative)."""
    from codetrials.context_firewall.graph import build_graph
    from codetrials.context_firewall.influence import analyze_influence
    from codetrials.db import RunRepository

    history = RunRepository(repo_root)
    sessions = history.list_runtime_sessions(limit)
    counts = {"block": 0, "require_approval": 0, "warn": 0, "allow": 0}
    actions = 0
    for session in sessions:
        report = analyze_influence(build_graph(repo_root, session.id))
        for action in report.actions:
            actions += 1
            counts[action.decision_hint] = counts.get(action.decision_hint, 0) + 1
    return PolicySimulation(
        sessions_considered=len(sessions), actions_considered=actions,
        would_block=counts["block"], would_require_approval=counts["require_approval"],
        would_warn=counts["warn"], would_allow=counts["allow"],
    )
