"""Tests for the GitHub release assurance artifacts (Phase 18)."""

from __future__ import annotations

import json

from codetrials.release_assurance.pr import render_check, render_comment, render_deployment_check

_ALLOWED_GATE: dict[str, object] = {
    "decision": "release_allowed_with_monitoring",
    "reason_codes": ["PAYMENT_ROUTE_CHANGED", "CANARY_REQUIRED"],
    "required_actions": ["ACV package verified", "validation proof verified"],
}
_BLOCKED_GATE: dict[str, object] = {
    "decision": "release_blocked",
    "reason_codes": ["MISSING_ACV_EVIDENCE"],
    "required_actions": ["attach ACV package before release"],
}
_PLAN: dict[str, object] = {"strategy": "canary", "required_monitors": ["payment_failure_rate"],
                            "rollback_required": True}


def test_comment_allowed_with_monitoring() -> None:
    comment = render_comment(_ALLOWED_GATE, _PLAN, ["payment_failure_rate", "error_rate"])
    assert "codetrials-release-assurance-comment:v1" in comment
    assert "RELEASE ALLOWED WITH MONITORING" in comment
    assert "payment_failure_rate" in comment
    assert "attest-verify" in comment


def test_comment_blocked() -> None:
    comment = render_comment(_BLOCKED_GATE, _PLAN, [])
    assert "RELEASE BLOCKED" in comment
    assert "attach ACV package" in comment


def test_check_conclusions() -> None:
    assert render_check(_ALLOWED_GATE)["conclusion"] == "success"
    assert render_check(_BLOCKED_GATE)["conclusion"] == "failure"
    require = render_check({"decision": "release_requires_approval", "reason_codes": []})
    assert require["conclusion"] == "action_required"


def test_deployment_check() -> None:
    allowed = render_deployment_check(_ALLOWED_GATE, _PLAN)
    assert allowed["deployment_allowed"] is True
    blocked = render_deployment_check(_BLOCKED_GATE, _PLAN)
    assert blocked["deployment_allowed"] is False


def test_public_safe() -> None:
    blob = render_comment(_ALLOWED_GATE, _PLAN, ["payment_failure_rate"])
    blob += json.dumps(render_check(_ALLOWED_GATE))
    blob += json.dumps(render_deployment_check(_ALLOWED_GATE, _PLAN))
    for forbidden in ("file_path", "username", "/users/", "pr_body", "https://github.com"):
        assert forbidden not in blob
