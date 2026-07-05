# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 18: buyer-ready enterprise report."""

from __future__ import annotations

from codetrials.enterprise.audit_log import build_from_artifacts, render_jsonl
from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.proof import build_proof
from codetrials.enterprise.report import (
    REPORT_SECTIONS,
    build_report_data,
    render_html,
    render_markdown,
    report_is_safe,
)


def _artifacts() -> dict[str, object]:
    evaluation = {"evaluation_id": "ctenteval_x", "worst_decision": "gateway_dataflow_blocked",
                  "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]}
    inventory = {"inventory_id": "ctentinv_x", "coverage": "complete", "risk_bucket": "critical",
                 "integrations_present": ["mcp-inventory.json"],
                 "assets": {"agent_identities": 2, "tools": 5, "mcp_servers": 5, "repos": 3}}
    mcp = {"risk_summary": {"critical": 1}, "flag_summary": {"unsigned": 1}}
    audit = render_jsonl(build_from_artifacts(
        {"enterprise-inventory.json": inventory, "evaluation.json": evaluation}))
    artifacts: dict[str, object] = {
        "enterprise-config.yaml": "version: '1.0'\n",
        "enterprise-inventory.json": inventory,
        "enterprise-policy.yaml": "profile: github-mcp-ci\n",
        "evaluation.json": evaluation,
        "mcp-inventory.json": mcp,
        "ci-events.json": {"run_count": 5},
        "secrets-provider.json": {"scopes": ["github_pr_create"], "stores_secret_values": False},
        "audit-log.jsonl": audit,
    }
    artifacts["enterprise-proof.json"] = build_proof(artifacts).to_dict()
    return artifacts


def test_report_data_has_all_sections() -> None:
    data = build_report_data(_artifacts())
    for section in REPORT_SECTIONS:
        assert section in data


def test_report_includes_recommendations_and_deployment() -> None:
    data = build_report_data(_artifacts())
    assert data["recommended_next_steps"]
    assert "helm (Kubernetes)" in data["deployment_options"]


def test_proof_verification_valid() -> None:
    data = build_report_data(_artifacts())
    assert data["proof_verification"]["status"] == "valid"


def test_blocked_actions_surfaced() -> None:
    data = build_report_data(_artifacts())
    assert data["blocked_actions"]["count"] >= 1


def test_html_and_markdown_render() -> None:
    data = build_report_data(_artifacts())
    html = render_html(data)
    md = render_markdown(data)
    assert "<h1>" in html
    assert "# CodeTrials Enterprise Agent Security Gateway" in md
    assert "Recommended Next Steps" in md


def test_report_is_privacy_safe() -> None:
    data = build_report_data(_artifacts())
    assert report_is_safe(data)
    assert find_forbidden_keys(data) == []
    assert "example-org" not in render_html(data)
