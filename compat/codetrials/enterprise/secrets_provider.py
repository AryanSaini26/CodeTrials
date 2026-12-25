"""Fixture secrets-provider adapter and broker policy (v2.3).

A **fixture-only** secrets broker for the enterprise gateway. It never stores, generates, or
emits real secret values — leases carry only a hash of a synthetic ``fixture:<scope>:<ttl>`` token,
mirroring the Gateway credential broker. This is NOT a secrets manager: it models scoped, short-
lived, policy-governed credential *brokering* so a real provider can be wired later behind this API.
"""

from __future__ import annotations

from codetrials.enterprise.common import make_id, sha

# Credential-scope categories the broker understands, mapped to gateway permission categories.
SECRET_SCOPES: dict[str, tuple[str, ...]] = {
    "github_read": ("git_read", "github_issue_read"),
    "github_pr_create": ("git_read", "github_pr_create"),
    "ci_read": ("ci_read",),
    "ci_write": ("ci_write",),
    "deployment": ("deployment_action",),
    "secret_read": ("secret_read",),
}

# Scopes that require approval / short TTL and are denied under strict broker policy.
SENSITIVE_SCOPES: frozenset[str] = frozenset({"secret_read", "deployment", "ci_write"})

LEASE_STATES: tuple[str, ...] = (
    "credential_issued", "credential_active", "credential_expired", "credential_revoked",
    "credential_denied",
)


def fixture_provider() -> dict[str, object]:
    """Return a fixture secrets-provider config. Public-safe: scope categories only, no values."""
    return {
        "provider_id": "enterprise-secrets-fixture-v1",
        "provider_category": "fixture",
        "stores_secret_values": False,
        "scopes": sorted(SECRET_SCOPES),
        "sensitive_scopes": sorted(SENSITIVE_SCOPES),
        "note": ("Fixture provider: brokers scoped, short-lived credential leases. No real secret "
                 "values are ever stored or emitted; only synthetic-token hashes are retained."),
    }


def broker_policy(profile: str = "default") -> str:
    """Return a deterministic YAML broker policy for a profile."""
    strict = profile == "strict"
    return (
        "# CodeTrials secrets-broker policy (enterprise, fixture-only).\n"
        "version: \"1.0\"\n"
        f"profile: {profile}\n"
        "default_ttl: short\n"
        f"deny_sensitive_scopes: {'true' if strict else 'false'}\n"
        "require_approval_for:\n"
        + "".join(f"  - {scope}\n" for scope in sorted(SENSITIVE_SCOPES))
        + "max_ttl_by_scope:\n"
        "  secret_read: short\n"
        "  deployment: short\n"
        "  github_pr_create: medium\n"
        "note: fixture-only; no secret values are ever brokered.\n"
    )


def validate_broker_policy(text: str) -> list[str]:
    """Return validation errors for a broker policy; empty means valid."""
    errors: list[str] = []
    if "version:" not in text:
        errors.append("broker policy must declare a version")
    if "profile:" not in text:
        errors.append("broker policy must declare a profile")
    if "default_ttl:" not in text:
        errors.append("broker policy must declare a default_ttl")
    if "require_approval_for:" not in text:
        errors.append("broker policy must declare require_approval_for")
    return errors


def _policy_is_strict(policy_text: str | None) -> bool:
    return policy_text is not None and "deny_sensitive_scopes: true" in policy_text


def lease_fixture(
    scope: str, *, status: str = "credential_active", broker_policy_text: str | None = None
) -> dict[str, object]:
    """Issue a fixture credential lease for a scope. Never stores or emits a secret value."""
    reason_codes: list[str] = []
    if scope not in SECRET_SCOPES:
        decision = "credential_denied"
        reason_codes.append("GATEWAY_CREDENTIAL_SCOPE_EXCEEDED")
    elif _policy_is_strict(broker_policy_text) and scope in SENSITIVE_SCOPES:
        decision = "credential_denied"
        reason_codes.append("GATEWAY_SECRET_ACCESS_BLOCKED")
    else:
        decision = status if status in LEASE_STATES else "credential_active"

    ttl = "short" if scope in SENSITIVE_SCOPES else "medium"
    covered = SECRET_SCOPES.get(scope, ())
    # Synthetic token — only its hash is ever retained. No real secret material exists.
    synthetic_token = f"fixture:{scope}:{ttl}"
    return {
        "lease_id": make_id("ctseclease", [scope, ttl, decision]),
        "scope": scope,
        "scope_category": scope,
        "covered_permissions": list(covered),
        "ttl_bucket": ttl,
        "requires_approval": scope in SENSITIVE_SCOPES,
        "status": decision,
        "reason_codes": list(dict.fromkeys(reason_codes)),
        "lease_secret_hash": sha(synthetic_token),
        "stores_secret_value": False,
    }


def revoke_fixture_lease(lease: dict[str, object], *, confirm: bool = False) -> dict[str, object]:
    """Revoke a fixture lease (confirm-gated)."""
    if not confirm:
        return lease
    revoked = dict(lease)
    revoked["status"] = "credential_revoked"
    return revoked


def lease_is_valid(lease: dict[str, object]) -> bool:
    return str(lease.get("status")) in {"credential_active", "credential_issued"}
