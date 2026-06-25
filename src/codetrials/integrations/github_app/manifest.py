"""Build a GitHub App registration manifest and diagnose local setup."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


def app_manifest(
    name: str = "CodeTrials",
    *,
    url: str = "https://github.com/AryanSaini26/CodeTrials",
    webhook_url: str = "https://example.invalid/webhook",
) -> dict[str, object]:
    """Return a GitHub App manifest for one-click registration."""
    return {
        "name": name,
        "url": url,
        "hook_attributes": {"url": webhook_url, "active": True},
        "redirect_url": webhook_url,
        "public": False,
        "default_permissions": {
            "checks": "write",
            "contents": "read",
            "pull_requests": "write",
            "issues": "write",
            "metadata": "read",
        },
        "default_events": [
            "pull_request",
            "issue_comment",
            "check_suite",
        ],
    }


@dataclass(frozen=True, slots=True)
class AppDoctorCheck:
    name: str
    ok: bool
    detail: str


def app_doctor(repo_root: Path) -> tuple[AppDoctorCheck, ...]:
    """Diagnose local GitHub App development prerequisites."""
    checks: list[AppDoctorCheck] = []
    secret = os.environ.get("GITHUB_APP_WEBHOOK_SECRET")
    checks.append(
        AppDoctorCheck(
            "webhook-secret",
            secret is not None,
            "GITHUB_APP_WEBHOOK_SECRET set" if secret else "set GITHUB_APP_WEBHOOK_SECRET",
        )
    )
    fixture = repo_root / "fixtures" / "pull_request.json"
    checks.append(
        AppDoctorCheck(
            "fixture",
            fixture.is_file(),
            str(fixture) if fixture.is_file() else "fixtures/pull_request.json missing",
        )
    )
    tunnel = shutil.which("ngrok") or shutil.which("cloudflared")
    checks.append(
        AppDoctorCheck(
            "tunnel",
            tunnel is not None,
            tunnel or "no ngrok/cloudflared found (optional, for receiving real webhooks)",
        )
    )
    return tuple(checks)
