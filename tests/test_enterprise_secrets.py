# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11: fixture secrets provider and broker policy."""

from __future__ import annotations

import json

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.secrets_provider import (
    broker_policy,
    fixture_provider,
    lease_fixture,
    lease_is_valid,
    revoke_fixture_lease,
    validate_broker_policy,
)


def test_provider_stores_no_secret_values() -> None:
    provider = fixture_provider()
    assert provider["stores_secret_values"] is False
    assert "github_pr_create" in provider["scopes"]
    assert find_forbidden_keys(provider) == []


def test_broker_policy_validates() -> None:
    assert validate_broker_policy(broker_policy()) == []
    assert validate_broker_policy(broker_policy("strict")) == []


def test_invalid_broker_policy_fails() -> None:
    assert validate_broker_policy("nonsense: true\n")


def test_valid_lease_no_secret_value() -> None:
    lease = lease_fixture("github_pr_create")
    assert lease["status"] == "credential_active"
    assert lease["stores_secret_value"] is False
    assert lease["lease_secret_hash"]
    # never a raw value
    blob = json.dumps(lease)
    assert "fixture:" not in blob  # only the hash is stored, not the synthetic token
    assert lease_is_valid(lease)
    assert find_forbidden_keys(lease) == []


def test_denied_lease_unknown_scope() -> None:
    lease = lease_fixture("root_all")
    assert lease["status"] == "credential_denied"
    assert "GATEWAY_CREDENTIAL_SCOPE_EXCEEDED" in lease["reason_codes"]


def test_strict_policy_denies_sensitive_scope() -> None:
    lease = lease_fixture("secret_read", broker_policy_text=broker_policy("strict"))
    assert lease["status"] == "credential_denied"
    assert not lease_is_valid(lease)


def test_expired_and_revoked_leases() -> None:
    expired = lease_fixture("ci_read", status="credential_expired")
    assert expired["status"] == "credential_expired"
    assert not lease_is_valid(expired)
    active = lease_fixture("github_read")
    # revoke is confirm-gated
    assert revoke_fixture_lease(active, confirm=False)["status"] == "credential_active"
    assert revoke_fixture_lease(active, confirm=True)["status"] == "credential_revoked"
