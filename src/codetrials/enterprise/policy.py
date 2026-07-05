"""Enterprise policy profiles (v2.3).

Buyer-ready default policies that wrap the Gateway policy engine. Each profile carries a ``mode``
(``enforce`` or ``observe``) and a Gateway policy section consumed by
``gateway.policy.evaluate_call``. ``observe`` profiles downgrade blocking decisions to warnings so a
team can roll out safely before
enforcing. Deterministic YAML render/parse; no third-party YAML dependency. Public-safe throughout.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.reasons import POLICY_PROFILES
from codetrials.gateway.policy import default_policy

POLICY_VERSION = "1.0"
POLICY_MODES: tuple[str, ...] = ("enforce", "observe")

# Per-profile Gateway policy knobs. Missing keys fall back to gateway.default_policy().
_PROFILE_GATEWAY: dict[str, dict[str, object]] = {
    "observe-only": {
        "require_signature": True, "require_attestation": False, "require_context": False,
        "credential_scope_enforced": True, "secret_access": "require_approval",
        "blocked_permission_categories": [],
    },
    "github-mcp-ci": {
        "require_signature": True, "require_attestation": True, "require_context": True,
        "credential_scope_enforced": True, "secret_access": "require_approval",
        "blocked_permission_categories": [],
    },
    "strict-security": {
        "require_signature": True, "require_attestation": True, "require_context": True,
        "credential_scope_enforced": True, "secret_access": "block",
        "blocked_permission_categories": ["network_access", "shell_run"],
    },
    "regulated-fintech": {
        "require_signature": True, "require_attestation": True, "require_context": True,
        "credential_scope_enforced": True, "secret_access": "block",
        "blocked_permission_categories": ["network_access", "shell_run", "database_write"],
    },
    "startup-default": {
        "require_signature": True, "require_attestation": False, "require_context": True,
        "credential_scope_enforced": True, "secret_access": "require_approval",
        "blocked_permission_categories": [],
    },
}

_PROFILE_MODE: dict[str, str] = {profile: "enforce" for profile in POLICY_PROFILES}
_PROFILE_MODE["observe-only"] = "observe"


def profile_policy(profile: str) -> dict[str, object]:
    """Return an enterprise policy for a profile (raises for unknown profiles)."""
    if profile not in POLICY_PROFILES:
        raise ValueError(f"unknown policy profile: {profile}")
    gateway = {**default_policy(), **_PROFILE_GATEWAY[profile]}
    return {
        "version": POLICY_VERSION,
        "profile": profile,
        "mode": _PROFILE_MODE[profile],
        "gateway": gateway,
    }


def gateway_policy_for(policy: dict[str, object]) -> dict[str, object]:
    """Extract the Gateway policy section for ``evaluate_call``."""
    gateway = policy.get("gateway")
    if isinstance(gateway, dict):
        return {**default_policy(), **cast("dict[str, object]", gateway)}
    return default_policy()


def apply_mode(decision: str, mode: str) -> str:
    """Under ``observe`` mode, downgrade hard-blocking decisions to a warning."""
    if mode != "observe":
        return decision
    downgraded = {
        "gateway_block", "gateway_dataflow_blocked", "gateway_signature_invalid",
        "gateway_quarantine_tool", "gateway_kill_session", "gateway_revoke_credential",
    }
    return "gateway_warn" if decision in downgraded else decision


def render_policy(policy: dict[str, object]) -> str:
    """Render an enterprise policy to deterministic YAML."""
    gateway = cast("dict[str, object]", policy.get("gateway", {}))
    lines = [
        f'version: "{policy.get("version", POLICY_VERSION)}"',
        f"profile: {policy.get('profile', 'github-mcp-ci')}",
        f"mode: {policy.get('mode', 'enforce')}",
        "gateway:",
    ]
    for key in sorted(gateway):
        value = gateway[key]
        if isinstance(value, bool):
            rendered = "true" if value else "false"
        elif isinstance(value, list):
            items = ", ".join(str(x) for x in cast("list[object]", value))
            rendered = f"[{items}]"
        else:
            rendered = str(value)
        lines.append(f"  {key}: {rendered}")
    return "\n".join(lines) + "\n"


def parse_policy(text: str) -> dict[str, object]:
    """Parse the deterministic YAML produced by :func:`render_policy`."""
    policy: dict[str, object] = {}
    gateway: dict[str, object] = {}
    in_gateway = False
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indented = raw_line.startswith((" ", "\t"))
        key, _, value = raw_line.strip().partition(":")
        key = key.strip()
        value = value.strip().strip('"')
        if not indented:
            if key == "gateway" and value == "":
                in_gateway = True
                continue
            in_gateway = False
            policy[key] = value
        elif in_gateway:
            gateway[key] = _coerce(value)
    if gateway:
        policy["gateway"] = gateway
    return policy


def _coerce(value: str) -> object:
    if value in {"true", "false"}:
        return value == "true"
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [item.strip() for item in inner.split(",") if item.strip()] if inner else []
    return value


def validate_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(policy.get("version", "")) != POLICY_VERSION:
        errors.append(f"version must be {POLICY_VERSION}")
    if str(policy.get("profile", "")) not in POLICY_PROFILES:
        errors.append(f"profile must be one of {', '.join(POLICY_PROFILES)}")
    if str(policy.get("mode", "")) not in POLICY_MODES:
        errors.append(f"mode must be one of {', '.join(POLICY_MODES)}")
    if not isinstance(policy.get("gateway"), dict):
        errors.append("gateway policy section is required")
    return errors


def is_valid_policy(policy: dict[str, object]) -> bool:
    return not validate_policy(policy)


def explain_policy(policy: dict[str, object]) -> str:
    gateway = cast("dict[str, object]", policy.get("gateway", {}))
    blocked = cast("list[object]", gateway.get("blocked_permission_categories", []))
    return (
        f"Profile {policy.get('profile')} in {policy.get('mode')} mode: "
        f"secret access = {gateway.get('secret_access')}, "
        f"attestation required = {gateway.get('require_attestation')}, "
        f"blocked permissions = {', '.join(str(b) for b in blocked) or 'none'}. "
        + ("Observe mode downgrades blocks to warnings for safe rollout."
           if policy.get("mode") == "observe" else "Enforce mode blocks risky flows.")
    )
