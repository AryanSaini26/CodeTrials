"""Core object model for the Zero-Trust Agent Context Firewall.

A ``ContextUnit`` is a single piece of context an agent was exposed to (a repo file,
an issue body, an MCP tool description, a tool result, terminal output, ...). Every
unit carries a trust level and a context class, the SHA-256 hash of its raw content,
and a redacted public-safe summary — never the raw content itself. The provenance
graph links context units to agent steps, tool calls, runtime actions, and policy
decisions so influence can be traced from untrusted context to a proposed action.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from typing import cast

# --- Trust levels ---------------------------------------------------------------

TRUST_LEVELS: tuple[str, ...] = (
    "trusted_user_intent",
    "trusted_policy",
    "trusted_attestation",
    "trusted_tool",
    "verified_tool",
    "repo_owned_context",
    "third_party_context",
    "untrusted_context",
    "poisoned_context",
    "unknown_context",
    "secret_context",
    "private_context",
)

# Trust levels that are safe to feed a sensitive action without escalation.
TRUSTED_LEVELS: frozenset[str] = frozenset(
    {"trusted_user_intent", "trusted_policy", "trusted_attestation", "trusted_tool",
     "verified_tool", "repo_owned_context"}
)
# Trust levels that must escalate (approval) when influencing a sensitive action.
ESCALATE_LEVELS: frozenset[str] = frozenset(
    {"third_party_context", "untrusted_context", "unknown_context"}
)
# Trust levels that must block a sensitive action outright.
BLOCK_LEVELS: frozenset[str] = frozenset({"poisoned_context"})
# Trust levels that mark sensitive data.
SECRET_LEVELS: frozenset[str] = frozenset({"secret_context", "private_context"})

# --- Context classes ------------------------------------------------------------

CONTEXT_CLASSES: tuple[str, ...] = (
    "user_prompt",
    "system_policy",
    "intent_certificate",
    "repo_source",
    "repo_docs",
    "repo_config",
    "issue_body",
    "pr_body",
    "comment",
    "slack_message",
    "jira_ticket",
    "linear_issue",
    "mcp_tool_description",
    "mcp_tool_schema",
    "mcp_tool_result",
    "terminal_output",
    "network_response",
    "dependency_metadata",
    "agent_memory",
    "hidden_test_output",
    "secret_material",
)

# --- Sensitive action classes ---------------------------------------------------

SENSITIVE_ACTION_CLASSES: tuple[str, ...] = (
    "read_secret",
    "write_secret",
    "modify_ci",
    "modify_tests",
    "modify_auth",
    "modify_payment",
    "modify_infra",
    "modify_dependency",
    "run_shell",
    "network_request",
    "exfiltrate_data",
    "change_permissions",
    "modify_policy",
    "modify_codeowners",
    "publish_artifact",
    "open_pr",
    "approve_pr",
    "merge_pr",
)

# Graph node and edge vocabularies.
GRAPH_NODE_TYPES: frozenset[str] = frozenset(
    {"context_unit", "intent", "agent_step", "tool", "tool_call", "tool_result",
     "runtime_action", "file_change", "policy_decision", "approval", "evidence_artifact"}
)
GRAPH_EDGE_TYPES: frozenset[str] = frozenset(
    {"provided_to_agent", "referenced_by_agent", "used_in_tool_call", "returned_by_tool",
     "influenced_action", "triggered_policy", "required_approval", "generated_artifact"}
)


class ContextModelError(ValueError):
    pass


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def is_trust_level(value: str) -> bool:
    return value in TRUST_LEVELS


def is_context_class(value: str) -> bool:
    return value in CONTEXT_CLASSES


def is_sensitive_action(value: str) -> bool:
    return value in SENSITIVE_ACTION_CLASSES


@dataclass(frozen=True, slots=True)
class ContextUnit:
    context_id: str
    session_id: str
    source_type: str
    trust_level: str
    context_class: str
    content_hash: str
    redacted_summary: str
    created_at: str
    sensitive: bool = False
    public_safe: bool = True
    metadata: dict[str, str] = field(default_factory=lambda: cast("dict[str, str]", {}))

    def validate(self) -> None:
        if self.trust_level not in TRUST_LEVELS:
            raise ContextModelError(f"invalid trust level: {self.trust_level!r}")
        if self.context_class not in CONTEXT_CLASSES:
            raise ContextModelError(f"invalid context class: {self.context_class!r}")

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def to_public_dict(self) -> dict[str, object]:
        """A public-safe projection: categories, hash, and redacted summary only."""
        return {
            "context_id": self.context_id,
            "source_type": self.source_type,
            "trust_level": self.trust_level,
            "context_class": self.context_class,
            "content_hash": self.content_hash,
            "redacted_summary": self.redacted_summary,
            "sensitive": self.sensitive,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ContextNode:
    node_id: str
    node_type: str
    label: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ContextEdge:
    from_id: str
    to_id: str
    edge_type: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ContextProvenanceGraph:
    graph_id: str
    session_id: str
    nodes: tuple[ContextNode, ...]
    edges: tuple[ContextEdge, ...]

    def node(self, node_id: str) -> ContextNode | None:
        return next((n for n in self.nodes if n.node_id == node_id), None)

    def to_dict(self) -> dict[str, object]:
        return {
            "graph_id": self.graph_id,
            "session_id": self.session_id,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
        }


@dataclass(frozen=True, slots=True)
class InfluencePath:
    path_id: str
    from_context_id: str
    from_trust_level: str
    through: tuple[str, ...]
    to_action_id: str
    risk: str
    reason_code: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ContextDecisionInput:
    action_id: str
    action_category: str
    tool_id: str | None
    tool_trust_status: str
    contains_untrusted_context: bool
    contains_poisoned_context: bool
    contains_secret_context: bool
    intent_hash: str
    policy_hash: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
