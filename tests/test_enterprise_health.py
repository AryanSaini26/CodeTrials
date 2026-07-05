# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 19: enterprise deployment health checks."""

from __future__ import annotations

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.health import build_health, health_is_safe, readiness_summary


def _healthy_artifacts() -> dict[str, object]:
    from codetrials.enterprise.audit_log import build_from_artifacts, render_jsonl
    from codetrials.enterprise.policy import profile_policy, render_policy
    from codetrials.enterprise.proof import build_proof

    inventory = {"inventory_id": "ctentinv_x"}
    evaluation = {"evaluation_id": "e", "worst_decision": "gateway_allow", "reason_codes": []}
    audit = render_jsonl(build_from_artifacts(
        {"enterprise-inventory.json": inventory, "evaluation.json": evaluation}))
    artifacts: dict[str, object] = {
        "enterprise-config.yaml": "version: '1.0'\n",
        "enterprise-policy.yaml": render_policy(profile_policy("github-mcp-ci")),
        "github-app-manifest.json": {"name": "CodeTrials"},
        "mcp-inventory.json": {"tool_count": 1},
        "ci-events.json": {"run_count": 1},
        "secrets-broker-policy.yaml": "version: '1.0'\n",
        "enterprise-inventory.json": inventory,
        "evaluation.json": evaluation,
        "audit-log.jsonl": audit,
    }
    artifacts["enterprise-proof.json"] = build_proof(artifacts).to_dict()
    return artifacts


def test_healthy_deployment() -> None:
    health = build_health(_healthy_artifacts())
    assert health["healthy"] is True
    assert health["state"] == "enterprise_ready"
    assert health["required_failures"] == 0


def test_unhealthy_missing_config_and_policy() -> None:
    health = build_health({"mcp-inventory.json": {"tool_count": 1}})
    assert health["healthy"] is False
    assert health["required_failures"] >= 1


def test_invalid_policy_flagged() -> None:
    artifacts = _healthy_artifacts()
    artifacts["enterprise-policy.yaml"] = "garbage: true\n"
    health = build_health(artifacts)
    policy_check = next(c for c in health["checks"] if c["name"] == "policy valid")
    assert policy_check["ok"] is False


def test_readiness_summary_and_privacy() -> None:
    health = build_health(_healthy_artifacts())
    assert health_is_safe(health)
    assert find_forbidden_keys(health) == []
    summary = readiness_summary(health)
    assert "readiness" in summary.lower()
    assert "| Check |" in summary
