# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 13: WorkGraph execution engine (fixture/observe/enforce, confirm-gated)."""

from __future__ import annotations

import pytest

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.execute import (
    ExecutionError,
    cancel_run,
    pause_run,
    resume_run,
    run_result_from_dict,
    run_workgraph,
)
from codetrials.workgraph.routing import apply_routing, route_workgraph
from tests.workgraph_fixtures import compiled


def _run(kind: str, mode: str = "fixture"):
    _, graph = compiled(kind)
    routing = route_workgraph(graph)
    return run_workgraph(apply_routing(graph, routing), routing, mode=mode)


def test_fixture_run_end_to_end() -> None:
    result = _run("feature")
    assert result.node_results
    assert result.graph_status in {"graph_verified", "graph_partially_verified", "graph_running"}
    assert find_forbidden_keys(result.to_dict()) == []
    assert run_result_from_dict(result.to_dict()).run_id == result.run_id


def test_enforce_requires_confirm() -> None:
    _, graph = compiled("feature")
    routing = route_workgraph(graph)
    with pytest.raises(ExecutionError):
        run_workgraph(apply_routing(graph, routing), routing, mode="enforce", confirm=False)


def test_pause_resume_cancel() -> None:
    result = _run("feature")
    assert pause_run(result).graph_status == "graph_paused"
    assert resume_run(result, confirm=True).graph_status == "graph_running"
    assert cancel_run(result, confirm=True).graph_status == "graph_failed"
    with pytest.raises(ExecutionError):
        resume_run(result, confirm=False)
