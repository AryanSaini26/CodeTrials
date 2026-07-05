# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 12: red-team remediation planner + policy pack."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.evaluate import evaluate_run
from codetrials.redteam.policy_pack import (
    apply_policy_pack,
    build_policy_pack,
    is_valid_policy_pack,
    pack_is_safe,
    render_policy_pack,
    validate_policy_pack,
)
from codetrials.redteam.reasons import REMEDIATION_CATEGORIES
from codetrials.redteam.remediation import (
    build_remediation_plan,
    build_report,
    explain_plan,
    plan_is_safe,
)
from codetrials.redteam.runner import run_suite
from codetrials.redteam.suite import generate_suite


def _plan() -> dict[str, object]:
    evaluation = evaluate_run(run_suite(generate_suite("strict-security"), mode="fixture"))
    return build_remediation_plan(evaluation)


def test_plan_has_fixes_for_bypasses() -> None:
    plan = _plan()
    assert plan["remediation_count"] >= 1
    for remediation in plan["remediations"]:
        assert remediation["remediation_category"] in REMEDIATION_CATEGORIES
        assert remediation["reason_codes"]
        assert remediation["evidence_hash"]


def test_plan_privacy_and_explain() -> None:
    plan = _plan()
    assert plan_is_safe(plan)
    assert find_forbidden_keys(plan) == []
    assert "fixes" in explain_plan(plan)
    assert "<table" in build_report(plan)


def test_policy_pack_generates_and_validates() -> None:
    pack = build_policy_pack(_plan())
    assert is_valid_policy_pack(pack)
    assert validate_policy_pack(pack) == []
    text = render_policy_pack(pack)
    assert "schema_version" in text
    assert "rules:" in text
    assert pack_is_safe(pack)


def test_policy_pack_apply_confirm_gated() -> None:
    pack = build_policy_pack(_plan())
    assert apply_policy_pack(pack, confirm=False)["applied"] is False
    assert apply_policy_pack(pack, confirm=True)["applied"] is True


def test_invalid_policy_pack_detected() -> None:
    errors = validate_policy_pack({"schema_version": "9", "rules": [{"target_policy": "nope"}]})
    assert errors
