# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 15: approval workflow."""

from __future__ import annotations

import pytest

from codetrials.gateway.approvals import ApprovalError, approve, create_approval, deny
from codetrials.gateway.call import CallDecision
from codetrials.gateway.common import find_forbidden_keys

_DECISION = CallDecision("c1", "gateway_require_approval", ("GATEWAY_UNSAFE_PERMISSION",),
                         "deployment_action", "production_sensitive", "high")


def test_create_and_approve() -> None:
    request = create_approval(_DECISION)
    assert request.status == "pending"
    assert find_forbidden_keys(request.to_dict()) == []
    assert approve(request, confirm=True).status == "approved"
    assert deny(request, confirm=True).status == "denied"


def test_confirm_required() -> None:
    request = create_approval(_DECISION)
    with pytest.raises(ApprovalError):
        approve(request, confirm=False)
