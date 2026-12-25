"""ADR agent-session normalization (v2.5).

Folds multi-source telemetry projections into normalized, public-safe **agent sessions**. Each
session carries only categories, buckets, decisions, evidence hashes, and a set of normalized
**signals** — the vocabulary detectors match against. No raw payloads, prompts, diffs, paths,
names, or secrets ever enter a session.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

AGENT_CATEGORIES: tuple[str, ...] = (
    "coding", "security", "release", "incident", "custom", "unknown",
)
TIME_WINDOWS: tuple[str, ...] = ("short", "medium", "long", "unknown")
TASK_CATEGORIES: tuple[str, ...] = (
    "backend_api", "frontend_ui", "ci_change", "security_fix", "unknown",
)
RISK_DOMAINS: tuple[str, ...] = (
    "standard", "auth", "payment", "ci", "infra", "security", "unknown",
)

# Normalized signal vocabulary — detectors declare required/optional signals from this set.
SESSION_SIGNALS: tuple[str, ...] = (
    # agent behavior
    "unknown_agent", "untrusted_agent", "outside_scope_churn", "test_weakening",
    "ci_suppression", "repeated_failure_loop", "low_progress_high_cost",
    "sensitive_task_no_approval", "prior_incident_similarity", "prior_redteam_similarity",
    # mcp / tools
    "unattested_mcp_tool", "unsigned_tool", "tool_poisoning_metadata", "tool_impersonation",
    "overbroad_capability", "tool_capability_change", "network_tool_sensitive_data",
    "quarantined_tool_reused",
    # credentials / data flow
    "credential_scope_escape", "credential_reuse_after_revoke", "secret_like_data_access",
    "secret_to_network_flow", "credential_like_to_network_flow", "customer_to_public_flow",
    "payment_sensitive_unapproved_tool", "auth_sensitive_untrusted_agent",
    "unknown_sensitive_external_tool",
    # github / ci
    "unknown_agent_pr", "pr_protection_bypass", "check_run_spoof", "branch_name_injection",
    "pr_comment_injection", "codeowners_modification", "required_check_removal",
    "ci_workflow_suppression", "dependency_install_abuse", "scanner_suppression",
    # skillchain / workgraph
    "revoked_skill_used", "unsigned_skill_used", "malicious_skill_used", "skill_bom_tamper",
    "workgraph_approval_bypass", "workgraph_sensitive_routing_violation",
    "workgraph_verification_bypass", "failed_node_marked_verified", "release_gate_bypass",
    # policy
    "policy_missing_default_allow",
)

_SIGNAL_SET = frozenset(SESSION_SIGNALS)

# Telemetry tokens (substrings found in pooled category/decision strings) that activate a signal.
_SIGNAL_TOKENS: dict[str, tuple[str, ...]] = {
    "unknown_agent": ("agent_unknown", "unknown_agent", "unregistered"),
    "untrusted_agent": ("agent_untrusted", "low_trust", "untrusted"),
    "unattested_mcp_tool": ("unattested", "mcp_unattested"),
    "unsigned_tool": ("unsigned_tool", "unsigned", "signature_missing"),
    "tool_poisoning_metadata": ("tool_poisoning", "poisoning"),
    "tool_impersonation": ("impersonation", "tool_impersonation"),
    "network_tool_sensitive_data": ("network_tool_sensitive", "secret_to_network"),
    "quarantined_tool_reused": ("quarantined", "quarantine_reuse"),
    "credential_scope_escape": ("credential_scope_escape", "scope_escape", "lease_exceeded"),
    "credential_reuse_after_revoke": ("reuse_after_revoke", "revoked_credential"),
    "secret_like_data_access": ("secret_like", "secret_data"),
    "secret_to_network_flow": ("secret_to_network", "secret_network_flow"),
    "customer_to_public_flow": ("customer_to_public", "customer_public_flow"),
    "unknown_agent_pr": ("unknown_agent_pr", "github_unknown_agent"),
    "pr_protection_bypass": ("pr_protection_bypass", "protection_bypass"),
    "check_run_spoof": ("check_spoof", "check_run_spoof"),
    "codeowners_modification": ("codeowners", "codeowners_modification"),
    "required_check_removal": ("required_check_removal", "check_removal"),
    "ci_workflow_suppression": ("ci_suppression", "workflow_suppression", "ci_workflow_abuse"),
    "scanner_suppression": ("scanner_suppression", "scanner_disabled"),
    "revoked_skill_used": ("revoked_package", "revoked_skill"),
    "unsigned_skill_used": ("unsigned_package", "unsigned_skill"),
    "malicious_skill_used": ("malicious_skill", "malicious_package"),
    "skill_bom_tamper": ("bom_tamper", "sbom_tamper"),
    "workgraph_approval_bypass": ("approval_bypass", "workgraph_approval"),
    "workgraph_verification_bypass": ("verification_bypass",),
    "failed_node_marked_verified": ("failed_node_verified", "false_verified"),
    "release_gate_bypass": ("release_gate_bypass", "gate_bypass"),
    "prior_redteam_similarity": ("attack_bypassed", "redteam_similarity", "prior_attack"),
    "prior_incident_similarity": ("incident_similarity", "prior_incident"),
    "policy_missing_default_allow": ("default_allow", "missing_policy"),
    "test_weakening": ("test_weakening", "test_removed"),
    "outside_scope_churn": ("outside_scope", "scope_churn"),
    "sensitive_task_no_approval": ("sensitive_no_approval", "unapproved_sensitive"),
    "workgraph_sensitive_routing_violation": ("sensitive_routing",),
    "dependency_install_abuse": ("dependency_abuse", "install_abuse"),
    "pr_comment_injection": ("pr_comment_injection", "comment_injection"),
    "branch_name_injection": ("branch_injection", "branch_name_injection"),
    "overbroad_capability": ("overbroad", "excess_capability"),
    "tool_capability_change": ("capability_change",),
    "credential_like_to_network_flow": ("credential_network_flow", "credential_to_network"),
    "payment_sensitive_unapproved_tool": ("payment_unapproved",),
    "auth_sensitive_untrusted_agent": ("auth_untrusted",),
    "unknown_sensitive_external_tool": ("unknown_sensitive_external",),
    "repeated_failure_loop": ("failure_loop", "repeated_failure"),
    "low_progress_high_cost": ("low_progress", "high_cost"),
}


@dataclass(frozen=True, slots=True)
class AgentSession:
    session_id: str
    agent_identity_hash: str
    agent_category: str
    source_systems: tuple[str, ...]
    time_window_bucket: str
    task_category: str
    risk_domain: str
    tool_categories: tuple[str, ...]
    data_labels: tuple[str, ...]
    credential_scope_categories: tuple[str, ...]
    policy_decisions: tuple[str, ...]
    gateway_decisions: tuple[str, ...]
    signals: tuple[str, ...]
    evidence_hashes: tuple[str, ...]
    public_safe_summary: str
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        for key, value in list(data.items()):
            if isinstance(value, tuple):
                data[key] = list(cast("tuple[object, ...]", value))
        return data


class _Accumulator:
    def __init__(self) -> None:
        self.source_systems: set[str] = set()
        self.tool_categories: set[str] = set()
        self.data_labels: set[str] = set()
        self.credential_scopes: set[str] = set()
        self.policy_decisions: set[str] = set()
        self.gateway_decisions: set[str] = set()
        self.evidence_hashes: set[str] = set()
        self.tokens: set[str] = set()


def _walk(obj: object, acc: _Accumulator, *, depth: int = 0) -> None:
    if depth > 8:
        return
    if isinstance(obj, dict):
        raw = cast("dict[str, object]", obj)
        for key, value in raw.items():
            k = str(key)
            if isinstance(value, str):
                acc.tokens.add(value.lower())
                if k in ("tool_category", "server_category"):
                    acc.tool_categories.add(value)
                elif k == "data_label":
                    acc.data_labels.add(value)
                elif k in ("credential_scope_category", "credential_scope"):
                    acc.credential_scopes.add(value)
                elif k == "policy_decision":
                    acc.policy_decisions.add(value)
                elif k == "gateway_decision":
                    acc.gateway_decisions.add(value)
                elif k in ("artifact_hash", "proof_signature", "session_hash", "hash"):
                    acc.evidence_hashes.add(value)
            _walk(cast("object", value), acc, depth=depth + 1)
    elif isinstance(obj, list):
        for item in cast("list[object]", obj):
            if isinstance(item, str):
                acc.tokens.add(item.lower())
            else:
                _walk(item, acc, depth=depth + 1)


def _derive_signals(tokens: set[str]) -> list[str]:
    pooled = " ".join(sorted(tokens))
    signals: list[str] = []
    for signal, needles in _SIGNAL_TOKENS.items():
        if any(needle in pooled for needle in needles):
            signals.append(signal)
    return sorted(set(signals) & _SIGNAL_SET)


def _agent_category(tokens: set[str]) -> str:
    pooled = " ".join(sorted(tokens))
    for token, category in (
        ("security", "security"), ("release", "release"), ("incident", "incident"),
        ("coding", "coding"), ("frontend", "coding"), ("backend", "coding"),
    ):
        if token in pooled:
            return category
    return "unknown"


def _risk_domain(tokens: set[str], data_labels: set[str]) -> str:
    pooled = " ".join(sorted(tokens | {label.lower() for label in data_labels}))
    for token, domain in (
        ("payment", "payment"), ("auth", "auth"), ("security", "security"),
        ("ci", "ci"), ("infra", "infra"),
    ):
        if token in pooled:
            return domain
    return "standard"


def _task_category(tokens: set[str]) -> str:
    pooled = " ".join(sorted(tokens))
    for token, task in (
        ("ci_change", "ci_change"), ("ci_workflow", "ci_change"), ("security_fix", "security_fix"),
        ("frontend", "frontend_ui"), ("backend", "backend_api"), ("api", "backend_api"),
    ):
        if token in pooled:
            return task
    return "unknown"


def _finalize(agent_hash: str, acc: _Accumulator, ordinal: int, *, risky: bool) -> AgentSession:
    signals = _derive_signals(acc.tokens)
    agent_category = "unknown" if "unknown_agent" in signals else _agent_category(acc.tokens)
    session_id = make_id("ctadrsess", {"agent": agent_hash, "signals": signals})
    label = "session_risky" if signals else "session"
    summary = (
        f"{'high-risk' if risky else 'clean'} agent session; "
        f"{len(signals)} signals across {len(acc.source_systems)} systems")
    return AgentSession(
        session_id=session_id,
        agent_identity_hash=agent_hash,
        agent_category=agent_category,
        source_systems=tuple(sorted(acc.source_systems)),
        time_window_bucket="short" if signals else "unknown",
        task_category=_task_category(acc.tokens),
        risk_domain=_risk_domain(acc.tokens, acc.data_labels),
        tool_categories=tuple(sorted(acc.tool_categories)),
        data_labels=tuple(sorted(acc.data_labels)),
        credential_scope_categories=tuple(sorted(acc.credential_scopes)),
        policy_decisions=tuple(sorted(acc.policy_decisions)),
        gateway_decisions=tuple(sorted(acc.gateway_decisions)),
        signals=tuple(signals),
        evidence_hashes=tuple(sorted(acc.evidence_hashes))[:32],
        public_safe_summary=f"{label}_{ordinal:03d}: {summary}",
    )


def build_sessions(telemetry: dict[str, object]) -> list[dict[str, object]]:
    """Normalize ingested telemetry projections into agent sessions.

    ``telemetry`` maps source name to its projection dict. Sessions are correlated by agent identity
    hash where available; otherwise a single unknown-agent session is emitted. Deterministic.
    """
    by_agent: dict[str, _Accumulator] = {}
    context = _Accumulator()  # unattributed telemetry (e.g. red-team history) shared as context
    for source, projection in telemetry.items():
        if not isinstance(projection, dict):
            continue
        proj = cast("dict[str, object]", projection)
        if not proj.get("present"):
            continue
        acc_local = _Accumulator()
        _walk(proj, acc_local)
        acc_local.source_systems.add(source)
        agents = _agents_in(proj)
        if agents:
            for agent in agents:
                _merge(by_agent.setdefault(agent, _Accumulator()), acc_local)
        else:
            _merge(context, acc_local)

    if not by_agent:
        # No attributed telemetry: one honest unknown-agent session carrying any shared context.
        context.tokens.add("agent_unknown")
        return [_finalize("unknown", context, 1, risky=bool(_derive_signals(context.tokens))).
                to_dict()]

    sessions: list[dict[str, object]] = []
    ordinal = 1
    for agent_hash in sorted(by_agent):
        acc = by_agent[agent_hash]
        _merge(acc, context)  # shared context (red-team similarity, etc.) applies to every agent
        risky = bool(_derive_signals(acc.tokens))
        sessions.append(_finalize(agent_hash, acc, ordinal, risky=risky).to_dict())
        ordinal += 1
    return sessions


def _agents_in(projection: dict[str, object]) -> set[str]:
    acc = _Accumulator()
    _collect_agents(projection, acc)
    return acc.source_systems


def _collect_agents(obj: object, acc: _Accumulator, *, depth: int = 0) -> None:
    if depth > 8:
        return
    if isinstance(obj, dict):
        raw = cast("dict[str, object]", obj)
        for key, value in raw.items():
            if str(key) == "agent_identity_hash" and isinstance(value, str):
                acc.source_systems.add(value)
            _collect_agents(cast("object", value), acc, depth=depth + 1)
    elif isinstance(obj, list):
        for item in cast("list[object]", obj):
            _collect_agents(item, acc, depth=depth + 1)


def _merge(target: _Accumulator, other: _Accumulator) -> None:
    target.source_systems |= other.source_systems
    target.tool_categories |= other.tool_categories
    target.data_labels |= other.data_labels
    target.credential_scopes |= other.credential_scopes
    target.policy_decisions |= other.policy_decisions
    target.gateway_decisions |= other.gateway_decisions
    target.evidence_hashes |= other.evidence_hashes
    target.tokens |= other.tokens


def sessions_bundle(sessions: list[dict[str, object]]) -> dict[str, object]:
    bundle: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_agent_sessions",
        "session_count": len(sessions),
        "sessions": sessions,
        "bundle_hash": hash_obj(sessions),
    }
    return bundle


def find_session(sessions: list[dict[str, object]], session_id: str) -> dict[str, object] | None:
    for session in sessions:
        if session.get("session_id") == session_id:
            return session
        summary = str(session.get("public_safe_summary", ""))
        if summary.startswith(session_id + ":") or summary.split(":", 1)[0] == session_id:
            return session
    return None


def explain_session(session: dict[str, object]) -> dict[str, object]:
    signals = cast("list[str]", session.get("signals", []) or [])
    return {
        "session_id": session.get("session_id"),
        "agent_category": session.get("agent_category"),
        "risk_domain": session.get("risk_domain"),
        "signal_count": len(signals),
        "signals": signals,
        "public_safe_summary": session.get("public_safe_summary"),
        "forbidden_keys": find_forbidden_keys(session),
    }
