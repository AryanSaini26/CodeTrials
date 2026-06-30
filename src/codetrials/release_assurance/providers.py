"""Deployment provider adapters (fixture-first).

A registry of deployment providers with fixture adapters only. No adapter performs a real
deployment or mutation by default; calling one without configured credentials returns a
friendly, public-safe error. ``fixture`` produces a synthetic, public-safe deployment record
for demos and tests.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEPLOYMENT_PROVIDERS: tuple[str, ...] = (
    "github_actions", "gitlab_ci", "vercel", "netlify", "render", "flyio",
    "kubernetes", "helm", "argo_cd", "custom",
)

# Environment variable that would hold a real token for each provider (never required in
# fixture mode; only consulted by `doctor`).
_TOKEN_ENV: dict[str, str] = {
    "github_actions": "GITHUB_TOKEN",
    "gitlab_ci": "GITLAB_TOKEN",
    "vercel": "VERCEL_TOKEN",
    "netlify": "NETLIFY_AUTH_TOKEN",
    "render": "RENDER_API_KEY",
    "flyio": "FLY_API_TOKEN",
    "kubernetes": "KUBECONFIG",
    "helm": "KUBECONFIG",
    "argo_cd": "ARGOCD_AUTH_TOKEN",
    "custom": "CODETRIALS_DEPLOY_TOKEN",
}


class ProviderError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProviderStatus:
    provider: str
    available: bool
    mode: str
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "provider": self.provider, "available": self.available,
            "mode": self.mode, "detail": self.detail,
        }


def list_providers() -> tuple[str, ...]:
    return DEPLOYMENT_PROVIDERS


def doctor() -> list[ProviderStatus]:
    statuses: list[ProviderStatus] = []
    for provider in DEPLOYMENT_PROVIDERS:
        env = _TOKEN_ENV.get(provider, "")
        has_token = bool(os.environ.get(env)) if env else False
        statuses.append(ProviderStatus(
            provider=provider,
            available=True,  # fixture mode is always available
            mode="live" if has_token else "fixture",
            detail=("credentials detected; live calls still disabled by default"
                    if has_token else f"no {env} set; fixture mode"),
        ))
    return statuses


def fixture_record(provider: str) -> dict[str, object]:
    if provider not in DEPLOYMENT_PROVIDERS:
        raise ProviderError(
            f"unknown provider: {provider}; expected one of {', '.join(DEPLOYMENT_PROVIDERS)}")
    return {
        "provider": provider,
        "mode": "fixture",
        "deployment_status_bucket": "succeeded",
        "strategy": "canary",
        "environment_category": "staging",
        "rollback_available": True,
        "note": "Synthetic fixture record; no real deployment was performed.",
    }
