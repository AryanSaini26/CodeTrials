# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 9: gateway context."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.context import context_from_workgraph, manual_context, validate_context


def test_workgraph_context() -> None:
    wg = {"workgraph_id": "wg1", "repo_ref_hash": "h",
          "nodes": [{"node_id": "n1", "task_category": "backend_api", "risk_domain": "payment"}]}
    ctx = context_from_workgraph(wg, "n1")
    assert ctx.context_id.startswith("ctgwctx_")
    assert ctx.risk_domain == "payment"
    assert ctx.is_sensitive()
    assert validate_context(ctx) == []
    assert find_forbidden_keys(ctx.to_dict()) == []


def test_manual_context() -> None:
    ctx = manual_context(task_category="backend_api", risk_domain="standard")
    assert not ctx.is_sensitive()
