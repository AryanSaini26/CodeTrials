"""CodeTrials Zero-Trust Agent Context Firewall.

Trace every agent action back to trusted user intent, policy, tools, and context.
When an action is influenced by untrusted, poisoned, or secret context — or by an
unverified MCP/tool — block, stage, require approval, or warn before it executes.
Public artifacts carry only categories, trust levels, reason codes, hashes, and
redacted summaries; never raw context, source, secrets, or identities.
"""

from codetrials.context_firewall.classifier import (
    ContextClassification,
    classify_content,
)
from codetrials.context_firewall.graph import (
    build_graph,
    explain_graph,
    export_graph,
    graph_hash,
    graph_to_dot,
)
from codetrials.context_firewall.influence import (
    ActionInfluence,
    InfluenceReport,
    analyze_influence,
    influence_explanation,
    influence_report_hash,
)
from codetrials.context_firewall.intake import (
    classify_repo_path,
    default_trust_level,
    intake_file,
    intake_fixture,
    intake_runtime_session,
    intake_tool_schema,
    make_context_unit,
)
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
    "ActionInfluence",
    "ContextClassification",
    "ContextDecisionInput",
    "ContextEdge",
    "ContextModelError",
    "ContextNode",
    "ContextProvenanceGraph",
    "ContextUnit",
    "InfluencePath",
    "InfluenceReport",
    "analyze_influence",
    "build_graph",
    "classify_content",
    "classify_repo_path",
    "content_hash",
    "default_trust_level",
    "explain_graph",
    "export_graph",
    "get_unit",
    "graph_hash",
    "graph_to_dot",
    "influence_explanation",
    "influence_report_hash",
    "intake_file",
    "intake_fixture",
    "intake_runtime_session",
    "intake_tool_schema",
    "is_context_class",
    "is_sensitive_action",
    "is_trust_level",
    "latest_session_id",
    "load_graph",
    "load_latest_units",
    "load_units",
    "make_context_unit",
    "save_graph",
    "save_units",
]
