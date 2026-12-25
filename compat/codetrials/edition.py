"""Edition/packaging flags (documentation only — not enforced yet).

Describes which features belong to which product package so the architecture is
ready for paid tiers. Nothing here gates functionality today.
"""

from __future__ import annotations

from dataclasses import dataclass

EDITIONS = ("open-source", "team", "runtime", "self-hosted", "enterprise")


@dataclass(frozen=True, slots=True)
class Edition:
    name: str
    features: dict[str, bool]


# The default open-source edition: everything local is on; hosted upload is off
# until a backend is configured.
_DEFAULT_FEATURES: dict[str, bool] = {
    "local_engine": True,
    "pr_ingestion": True,
    "slack_ingestion": True,
    "policy_as_code": True,
    "evidence_bundles": True,
    "dashboard": True,
    "github_action": True,
    "self_hosted_server": True,
    "private_reports": True,
    "cloud_upload": False,
    "org_analytics": True,
    "telemetry": True,
    # Runtime (pre-action enforcement) features — premium layer, off by default.
    "runtime_pre_action_enforcement": False,
    "runtime_live_proxy": False,
    "runtime_staged_actions": False,
    "runtime_tool_gateway": False,
    "runtime_agent_passports": False,
    "runtime_shadow_evaluation": False,
    "runtime_change_risk_scoring": False,
    "runtime_policy_simulation": False,
    "runtime_dashboard": False,
    "runtime_sdk_api": False,
}

# Features that define the Runtime edition.
_RUNTIME_FEATURES: dict[str, bool] = {
    "runtime_pre_action_enforcement": True,
    "runtime_live_proxy": True,
    "runtime_staged_actions": True,
    "runtime_tool_gateway": True,
    "runtime_agent_passports": True,
    "runtime_shadow_evaluation": True,
    "runtime_change_risk_scoring": True,
    "runtime_policy_simulation": True,
    "runtime_dashboard": True,
    "runtime_sdk_api": True,
}

_FEATURE_MATRIX: dict[str, dict[str, bool]] = {
    "open-source": dict(_DEFAULT_FEATURES),
    "team": {**_DEFAULT_FEATURES, "cloud_upload": True},
    "runtime": {**_DEFAULT_FEATURES, "cloud_upload": True, **_RUNTIME_FEATURES},
    "self-hosted": {**_DEFAULT_FEATURES, "cloud_upload": True, "self_hosted_server": True},
    "enterprise": {key: True for key in _DEFAULT_FEATURES},
}


def current_edition() -> Edition:
    """Return the active edition (always open-source until licensing is added)."""
    return Edition(name="open-source", features=dict(_DEFAULT_FEATURES))


def edition_features(name: str) -> Edition:
    if name not in _FEATURE_MATRIX:
        raise ValueError(f"unknown edition {name!r}; choose one of: {', '.join(EDITIONS)}")
    return Edition(name=name, features=dict(_FEATURE_MATRIX[name]))


def feature_matrix() -> dict[str, dict[str, bool]]:
    """Return the full edition-by-feature matrix."""
    return {name: dict(features) for name, features in _FEATURE_MATRIX.items()}
