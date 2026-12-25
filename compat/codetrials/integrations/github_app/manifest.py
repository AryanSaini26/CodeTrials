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


def install_url(app_slug: str = "codetrials") -> str:
    """Return the GitHub App installation URL for a given app slug."""
    return f"https://github.com/apps/{app_slug}/installations/new"


def first_run_checklist() -> str:
    """Return the first-run onboarding checklist for a newly installed app."""
    return (
        "CodeTrials GitHub App — first run:\n"
        "1. Install the app and select repositories.\n"
        "2. Create a project (hosted or self-hosted).\n"
        "3. Install a policy template (e.g. startup-standard).\n"
        "4. Choose which agents to evaluate.\n"
        "5. Open or sync a PR to trigger the first evaluation.\n"
        "6. Review the PR comment and check status.\n"
        "CodeTrials evaluates agent-generated PRs without uploading source by default.\n"
    )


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
