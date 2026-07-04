# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 7: requirement-to-WorkGraph compiler."""

from __future__ import annotations

from codetrials.workgraph.compiler import compile_workgraph
from codetrials.workgraph.graph import validate_workgraph
from codetrials.workgraph.impact import analyze_impact
from codetrials.workgraph.requirement import build_requirement
from tests.workgraph_fixtures import requirement_text


def _compile(kind: str):
    req = build_requirement(requirement_text(kind), source="fixture")
    return compile_workgraph(req, analyze_impact(req))


def test_feature_bugfix_migration_security_compile() -> None:
    for kind in ("feature", "payment", "security", "docs", "fullstack"):
        result = _compile(kind)
        assert validate_workgraph(result.workgraph).valid
        assert result.workgraph.nodes


def test_security_adds_human_guardrails() -> None:
    result = _compile("security")
    assert any(n.guardrail_profile in {"human_required", "appsec_validation_required"}
               for n in result.workgraph.nodes)


def test_unknown_compiles_conservatively() -> None:
    req = build_requirement("Do the thing with the stuff", source="text")
    result = compile_workgraph(req, analyze_impact(req))
    assert result.workgraph.nodes
    assert any(n.guardrail_profile == "pr_firewall" for n in result.workgraph.nodes) \
        or result.conservative
