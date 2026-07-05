# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 10: credential broker."""

from __future__ import annotations

import pytest

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.context import manual_context
from codetrials.gateway.credentials import (
    CredentialError,
    issue_credentials,
    lease_covers,
    plan_credentials,
    revoke_lease,
)
from tests.gateway_fixtures import claude, github


def test_plan_issue_revoke() -> None:
    plan = plan_credentials(claude(), github(), manual_context(risk_domain="standard"))
    assert plan.credential_plan_id.startswith("ctcredplan_")
    lease = issue_credentials(plan)
    assert lease.status == "credential_issued"
    assert lease_covers(lease, "github_pr_create")
    assert find_forbidden_keys(lease.to_dict()) == []
    revoked = revoke_lease(lease, confirm=True)
    assert revoked.status == "credential_revoked"


def test_revoke_requires_confirm() -> None:
    plan = plan_credentials(claude(), github(), manual_context())
    lease = issue_credentials(plan)
    with pytest.raises(CredentialError):
        revoke_lease(lease, confirm=False)


def test_no_secret_value_in_lease() -> None:
    plan = plan_credentials(claude(), github(), manual_context())
    lease = issue_credentials(plan)
    assert "fixture:" not in str(lease.to_dict())  # only the hash is retained
