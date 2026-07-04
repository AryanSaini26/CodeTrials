# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 8: WorkGraph templates instantiate as valid graphs."""

from __future__ import annotations

from codetrials.workgraph.graph import validate_workgraph
from codetrials.workgraph.templates import (
    instantiate_template,
    list_templates,
    show_template,
    template_to_dict,
)


def test_all_templates_instantiate_valid() -> None:
    assert len(list_templates()) == 13
    for name in list_templates():
        graph = instantiate_template(name, requirement_id="ctreq_x", risk_domain="standard",
                                     repo_ref_hash="h")
        assert validate_workgraph(graph).valid, name


def test_sensitive_templates_have_strict_guardrails() -> None:
    for name in ("security-fix", "auth-change", "payment-change"):
        specs = show_template(name)
        assert any(s.guardrail_profile in {"human_required", "appsec_validation_required"}
                   for s in specs)


def test_template_to_dict() -> None:
    payload = template_to_dict("backend-feature")
    assert payload["name"] == "backend-feature"
    assert payload["nodes"]
