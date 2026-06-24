"""Edition/packaging flags (documentation only — not enforced yet).

Describes which features belong to which product package so the architecture is
ready for paid tiers. Nothing here gates functionality today.
"""

from __future__ import annotations

from dataclasses import dataclass

EDITIONS = ("open-source", "team", "self-hosted", "enterprise")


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
}

_FEATURE_MATRIX: dict[str, dict[str, bool]] = {
    "open-source": dict(_DEFAULT_FEATURES),
    "team": {**_DEFAULT_FEATURES, "cloud_upload": True},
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
