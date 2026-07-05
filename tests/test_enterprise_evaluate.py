# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 14: enterprise event evaluation."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.ci import ingest_runs
from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.evaluate import (
    evaluate_events,
    evaluation_is_safe,
    explain_evaluation,
)
from codetrials.enterprise.github_agents import detect_agents
from codetrials.enterprise.github_events import ingest_events, normalize_ingested
from codetrials.enterprise.mcp import discover
from codetrials.enterprise.policy import profile_policy
from codetrials.enterprise.secrets_provider import broker_policy, lease_fixture

_FIX = Path(__file__).resolve().parents[1] / "fixtures/enterprise"


def _mcp() -> dict[str, object]:
    return discover(json.loads((_FIX / "mcp/servers.json").read_text(encoding="utf-8")))


def _ci() -> dict[str, object]:
    return ingest_runs(json.loads(
        (_FIX / "ci/github-actions-runs.json").read_text(encoding="utf-8")))


def _github() -> dict[str, object]:
    gh = json.loads((_FIX / "github/org-events.json").read_text(encoding="utf-8"))
    return detect_agents(normalize_ingested(ingest_events(gh)))


def test_safe_only_passes() -> None:
    safe_mcp = {"tools": [{"tool_category": "github", "signature_status": "valid",
                           "auth_mode": "token", "flags": []}]}
    evaluation = evaluate_events(mcp_inventory=safe_mcp, policy=profile_policy("github-mcp-ci"))
    assert evaluation["worst_decision"] == "gateway_allow"
    assert evaluation["enterprise_state"] == "enterprise_eval_passed"


def test_risky_mcp_blocks() -> None:
    evaluation = evaluate_events(mcp_inventory=_mcp(), policy=profile_policy("github-mcp-ci"))
    assert evaluation["worst_decision"] in {
        "gateway_dataflow_blocked", "gateway_signature_invalid", "gateway_quarantine_tool"}
    assert evaluation["enterprise_state"] == "enterprise_eval_blocked"


def test_ci_suspicious_warns_or_approval() -> None:
    evaluation = evaluate_events(ci_events=_ci(), policy=profile_policy("github-mcp-ci"))
    assert evaluation["worst_decision"] in {"gateway_require_approval", "gateway_warn"}


def test_secret_scope_violation_blocks() -> None:
    denied = lease_fixture("secret_read", broker_policy_text=broker_policy("strict"))
    evaluation = evaluate_events(secret_leases=[denied], policy=profile_policy("strict-security"))
    assert evaluation["worst_decision"] == "gateway_block"


def test_observe_mode_downgrades_to_warn() -> None:
    evaluation = evaluate_events(mcp_inventory=_mcp(), policy=profile_policy("observe-only"))
    assert evaluation["mode"] == "observe"
    assert evaluation["worst_decision"] == "gateway_warn"
    assert evaluation["raw_worst_decision"] != "gateway_warn"


def test_full_evaluation_privacy_safe() -> None:
    evaluation = evaluate_events(
        github_agents=_github(), mcp_inventory=_mcp(), ci_events=_ci(),
        policy=profile_policy("github-mcp-ci"))
    assert evaluation_is_safe(evaluation)
    assert find_forbidden_keys(evaluation) == []
    assert len(evaluation["sub_evaluations"]) == 3
    assert "worst decision" in explain_evaluation(evaluation)
