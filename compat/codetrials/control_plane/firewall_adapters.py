"""Fixture-driven non-GitHub firewall adapters."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

Platform = Literal["gitlab", "bitbucket"]

_FIXTURE_DIFF = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1 +1,2 @@
 print("ok")
+eval(user_input)
"""


@dataclass(frozen=True, slots=True)
class FirewallAdapterPlan:
    platform: Platform
    target: str
    policy_path: str
    dry_run: bool
    steps: tuple[str, ...]


def adapter_install_plan(
    platform: Platform,
    target: str,
    policy_path: str,
    *,
    dry_run: bool = True,
) -> FirewallAdapterPlan:
    """Return a local install plan for a non-GitHub adapter."""
    check_name = {
        "gitlab": "CodeTrials AI Agent MR Firewall",
        "bitbucket": "CodeTrials AI Agent PR Firewall",
    }[platform]
    return FirewallAdapterPlan(
        platform=platform,
        target=target,
        policy_path=policy_path,
        dry_run=dry_run,
        steps=(
            f"configure required check: {check_name}",
            f"run CodeTrials with policy: {policy_path}",
            "upload firewall-result.json, acv-package.json, policy-proof.json as artifacts",
            "route owner approval outside CodeTrials when required",
        ),
    )


def adapter_diff_or_error(
    platform: Platform,
    target: str,
    *,
    diff_text: str | None = None,
) -> str:
    """Return supplied or fixture diff; otherwise explain missing token/API support."""
    if diff_text is not None:
        return diff_text
    if target.startswith("fixture/"):
        return _FIXTURE_DIFF
    token_name = "GITLAB_TOKEN" if platform == "gitlab" else "BITBUCKET_TOKEN"
    if not os.environ.get(token_name):
        raise ValueError(
            f"{token_name} is not set; provide --diff-file for local fixture evaluation "
            "or configure a token for future API-backed adapter support."
        )
    raise ValueError(
        f"{platform} live API evaluation is not implemented in this release; "
        "provide --diff-file to evaluate a captured diff."
    )
