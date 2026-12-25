"""GitHub enforcement installer and doctor.

Makes CodeTrials enforceable through GitHub's existing workflow without making
destructive changes. The installer is dry-run by default and writes the Actions
workflow only when explicitly applied. The doctor reports what is and isn't in
place locally and which remote settings to verify.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

REQUIRED_CHECK_NAME = "CodeTrials / agent-pr-gate"
_WORKFLOW_PATH = ".github/workflows/codetrials.yml"


@dataclass(frozen=True, slots=True)
class EnforcementChange:
    target: str
    action: str  # create | update | verify
    detail: str


@dataclass(frozen=True, slots=True)
class EnforcementPlan:
    repo: str
    policy_path: str
    required_check: str
    changes: tuple[EnforcementChange, ...] = field(default_factory=tuple)


def plan_github_enforcement(
    repo_root: Path, repo: str, policy_path: Path
) -> EnforcementPlan:
    workflow = repo_root / _WORKFLOW_PATH
    changes: list[EnforcementChange] = []
    changes.append(
        EnforcementChange(
            target=_WORKFLOW_PATH,
            action="update" if workflow.is_file() else "create",
            detail="CodeTrials required-check workflow for agent PRs",
        )
    )
    codeowners = any(
        (repo_root / c).is_file() for c in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
    )
    changes.append(
        EnforcementChange(
            target="CODEOWNERS",
            action="verify",
            detail="present" if codeowners else "missing (owner routing limited)",
        )
    )
    changes.append(
        EnforcementChange(
            target="policy",
            action="verify",
            detail=f"apply {policy_path}" if policy_path.is_file() else f"missing {policy_path}",
        )
    )
    changes.append(
        EnforcementChange(
            target="branch-protection",
            action="verify",
            detail=f"require status check {REQUIRED_CHECK_NAME!r} (configure in GitHub)",
        )
    )
    changes.append(
        EnforcementChange(
            target="github-app-permissions",
            action="verify",
            detail="checks:write, pull_requests:write, contents:read",
        )
    )
    return EnforcementPlan(
        repo=repo,
        policy_path=str(policy_path),
        required_check=REQUIRED_CHECK_NAME,
        changes=tuple(changes),
    )


def apply_github_enforcement(repo_root: Path, plan: EnforcementPlan) -> list[str]:
    """Apply the non-destructive parts of the plan (write the workflow file)."""
    from codetrials.integrations.github_actions import write_github_actions

    applied: list[str] = []
    workflow = repo_root / _WORKFLOW_PATH
    write_github_actions(workflow, force=True)
    applied.append(f"wrote {_WORKFLOW_PATH}")
    return applied


@dataclass(frozen=True, slots=True)
class EnforcementCheck:
    name: str
    status: str  # ok | warn | fail
    detail: str


def doctor_github_enforcement(repo_root: Path, repo: str) -> list[EnforcementCheck]:
    import os

    checks: list[EnforcementCheck] = []
    workflow = repo_root / _WORKFLOW_PATH
    checks.append(
        EnforcementCheck(
            "workflow",
            "ok" if workflow.is_file() else "fail",
            f"{_WORKFLOW_PATH} {'present' if workflow.is_file() else 'missing'}",
        )
    )
    codeowners = next(
        (c for c in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
         if (repo_root / c).is_file()),
        None,
    )
    checks.append(
        EnforcementCheck(
            "codeowners",
            "ok" if codeowners else "warn",
            f"found {codeowners}" if codeowners else "no CODEOWNERS; owner routing limited",
        )
    )
    token = bool(os.environ.get("GITHUB_TOKEN"))
    checks.append(
        EnforcementCheck(
            "github-token",
            "ok" if token else "warn",
            "GITHUB_TOKEN set (branch-protection verification possible)"
            if token else "GITHUB_TOKEN not set; verify branch protection manually",
        )
    )
    checks.append(
        EnforcementCheck(
            "branch-protection",
            "warn",
            f"ensure {REQUIRED_CHECK_NAME!r} is a required status check on protected branches",
        )
    )
    return checks


def enforcement_report_markdown(plan: EnforcementPlan, *, dry_run: bool) -> str:
    mode = "DRY RUN — no changes made" if dry_run else "applied"
    lines = [
        f"# GitHub enforcement for {plan.repo} ({mode})",
        "",
        f"Required check: `{plan.required_check}`",
        f"Policy: `{plan.policy_path}`",
        "",
        "| Target | Action | Detail |",
        "| --- | --- | --- |",
    ]
    for change in plan.changes:
        lines.append(f"| {change.target} | {change.action} | {change.detail} |")
    lines.append("")
    return "\n".join(lines) + "\n"
