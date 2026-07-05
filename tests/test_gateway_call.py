# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 11: gateway call model."""

from __future__ import annotations

from codetrials.gateway.call import call_decision_from_dict, normalize_call
from codetrials.gateway.common import find_forbidden_keys
from tests.gateway_fixtures import SAFE_CALL, SECRET_CALL


def test_normalize_call() -> None:
    call = normalize_call(SAFE_CALL)
    assert call.call_id.startswith("ctcall_")
    assert call.permission_category == "github_pr_create"
    assert find_forbidden_keys(call.to_dict()) == []


def test_normalize_unknown_labels() -> None:
    call = normalize_call({"permission_category": "nope", "input_label": "nope"})
    assert call.permission_category == "unknown"
    assert call.input_label == "unknown_sensitive"


def test_decision_roundtrip() -> None:
    from codetrials.gateway.call import CallDecision

    decision = CallDecision("c1", "gateway_block", ("GATEWAY_AGENT_UNKNOWN",),
                            "network_access", "secret_like", "critical")
    assert call_decision_from_dict(decision.to_dict()).decision == "gateway_block"
    assert SECRET_CALL["input_label"] == "secret_like"
