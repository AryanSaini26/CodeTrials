"""CodeTrials Zero-Trust Agent Context Firewall.

Trace every agent action back to trusted user intent, policy, tools, and context.
When an action is influenced by untrusted, poisoned, or secret context — or by an
unverified MCP/tool — block, stage, require approval, or warn before it executes.
Public artifacts carry only categories, trust levels, reason codes, hashes, and
redacted summaries; never raw context, source, secrets, or identities.
"""

from codetrials.context_firewall.model import (
    CONTEXT_CLASSES,
    GRAPH_EDGE_TYPES,
    GRAPH_NODE_TYPES,
    SENSITIVE_ACTION_CLASSES,
    TRUST_LEVELS,
    ContextDecisionInput,
    ContextEdge,
    ContextModelError,
    ContextNode,
    ContextProvenanceGraph,
    ContextUnit,
    InfluencePath,
    content_hash,
    is_context_class,
    is_sensitive_action,
    is_trust_level,
)
from codetrials.context_firewall.store import (
    get_unit,
    latest_session_id,
    load_graph,
    load_latest_units,
    load_units,
    save_graph,
    save_units,
)

__all__ = [
    "CONTEXT_CLASSES",
    "GRAPH_EDGE_TYPES",
    "GRAPH_NODE_TYPES",
    "SENSITIVE_ACTION_CLASSES",
    "TRUST_LEVELS",
    "ContextDecisionInput",
    "ContextEdge",
    "ContextModelError",
    "ContextNode",
    "ContextProvenanceGraph",
    "ContextUnit",
    "InfluencePath",
    "content_hash",
    "get_unit",
    "is_context_class",
    "is_sensitive_action",
    "is_trust_level",
    "latest_session_id",
    "load_graph",
    "load_latest_units",
    "load_units",
    "save_graph",
    "save_units",
]
