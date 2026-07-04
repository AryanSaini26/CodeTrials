# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 19: policy-update planner, dry-run, and confirm-gated apply."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.policy_update import (
    PolicyUpdate,
    apply_policy_update_plan,
    build_policy_update_plan,
    policy_update_from_dict,
    render_dry_run,
    validate_policy_update_plan,
)
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_plan_targets_routing_guardrail_finops_release_incident() -> None:
    plan = build_policy_update_plan(scenario_evidence("incident-linked-agent-rollout"))
    targets = {u.target for u in plan.updates}
    assert plan.updates
    assert targets & {"agentops_routing_policy", "incident_sensitive_policy",
                      "agentops_guardrail_policy", "agent_finops_policy",
                      "release_assurance_policy"}
    assert validate_policy_update_plan(plan) == []


def test_invalid_update_rejected() -> None:
    plan = build_policy_update_plan(org_evidence())
    bad = replace(plan, updates=(PolicyUpdate("bogus_target", "x", "org", "detail", ()),))
    assert validate_policy_update_plan(bad)


def test_dry_run_and_confirm(tmp_path: Path) -> None:
    plan = build_policy_update_plan(org_evidence())
    assert "dry-run" in render_dry_run(plan)
    assert apply_policy_update_plan(tmp_path, plan, confirm=False)["applied"] is False
    assert apply_policy_update_plan(tmp_path, plan, confirm=True)["applied"] is True


def test_public_safe_and_roundtrip() -> None:
    plan = build_policy_update_plan(org_evidence())
    assert find_forbidden_keys(plan.to_dict()) == []
    assert policy_update_from_dict(plan.to_dict()).plan_id == plan.plan_id
