"""Guided onboarding artifacts for the Production Pilot Runtime."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.pilot.health import HealthCheck, build_health
from codetrials.pilot.runtime_store import pilot_latest

CHECKLIST_SECTIONS: tuple[str, ...] = (
    "install",
    "deployment",
    "privacy",
    "GitHub App",
    "webhooks",
    "MCP sensor",
    "CI connector",
    "telemetry",
    "ADR",
    "Trust Center",
    "pilot report",
    "security review package",
)

PROFILE_NOTES: dict[str, str] = {
    "github-mcp-ci": (
        "GitHub webhooks, MCP observe/proxy telemetry, and GitHub Actions CI are enabled "
        "as source-free pilot inputs."
    ),
    "github-only": "GitHub webhook telemetry only; MCP and CI can be added later.",
    "local-fixture": "Fixture-only local onboarding for demos and dry runs.",
}


@dataclass(frozen=True, slots=True)
class OnboardingItem:
    section: str
    status: str
    detail: str
    command: str

    @property
    def complete(self) -> bool:
        return self.status == "done"

    def to_dict(self) -> dict[str, object]:
        return {
            "section": self.section,
            "status": self.status,
            "detail": self.detail,
            "command": self.command,
        }


def _health_by_name(checks: tuple[HealthCheck, ...]) -> dict[str, HealthCheck]:
    return {check.name: check for check in checks}


def _item_from_check(
    section: str,
    check: HealthCheck | None,
    *,
    command: str,
) -> OnboardingItem:
    if check is None:
        return OnboardingItem(section, "todo", "health check is unavailable", command)
    status = "done" if check.state == "pass" else "todo"
    detail = check.detail if status == "done" else f"{check.state}: {check.detail}"
    return OnboardingItem(section, status, detail, command)


def _html_ready(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8").lower()
    except OSError:
        return False
    return "pending first refresh" not in text


def build_checklist_items(repo_root: Path) -> tuple[OnboardingItem, ...]:
    """Return the current onboarding checklist using public-safe health signals."""
    health = build_health(repo_root)
    checks = _health_by_name(health.checks)
    latest = pilot_latest(repo_root)
    pilot_report = latest / "pilot-report.html"
    security_package = repo_root / "pilot-security-review-package"
    report_item = OnboardingItem(
        "pilot report",
        "done" if _html_ready(pilot_report) else "todo",
        "buyer-ready pilot report is generated"
        if _html_ready(pilot_report)
        else "generate the pilot report after telemetry and feeds are ready",
        "codetrials pilot report <pilot-id> --format html",
    )
    security_item = OnboardingItem(
        "security review package",
        "done" if security_package.is_dir() else "todo",
        "security review package exists"
        if security_package.is_dir()
        else "generate the security review package in Phase 23",
        "codetrials pilot security-review-package --out pilot-security-review-package/",
    )
    return (
        OnboardingItem(
            "install",
            "done",
            "CodeTrials CLI is available in this environment",
            "uv sync --all-groups",
        ),
        _item_from_check(
            "deployment",
            checks.get("deployment bundle ready"),
            command="codetrials pilot init --out .codetrials/pilot/latest",
        ),
        _item_from_check(
            "privacy",
            checks.get("privacy policy ready"),
            command=(
                "codetrials pilot privacy policy validate "
                ".codetrials/pilot/latest/privacy-policy.yaml"
            ),
        ),
        _item_from_check(
            "GitHub App",
            checks.get("GitHub App ready"),
            command="codetrials pilot github-app manifest --profile observe-only",
        ),
        _item_from_check(
            "webhooks",
            checks.get("webhook ready"),
            command="codetrials pilot webhook status",
        ),
        _item_from_check(
            "MCP sensor",
            checks.get("MCP sensor ready"),
            command=(
                "codetrials pilot mcp sensor-config validate "
                ".codetrials/pilot/latest/mcp-sensor-config.json"
            ),
        ),
        _item_from_check(
            "CI connector",
            checks.get("CI connector ready"),
            command="codetrials pilot ci github-actions normalize",
        ),
        _item_from_check(
            "telemetry",
            checks.get("telemetry normalized"),
            command=(
                "codetrials pilot telemetry normalize --out "
                ".codetrials/pilot/latest/normalized-telemetry.json"
            ),
        ),
        _item_from_check(
            "ADR",
            checks.get("ADR feed ready"),
            command="codetrials pilot feed adr --out adr-pilot-feed.json",
        ),
        _item_from_check(
            "Trust Center",
            checks.get("Trust feed ready"),
            command="codetrials pilot feed trust --out trust-pilot-feed.json",
        ),
        report_item,
        security_item,
    )


def onboarding_status(repo_root: Path) -> dict[str, object]:
    items = build_checklist_items(repo_root)
    completed = sum(1 for item in items if item.complete)
    next_item = next((item for item in items if not item.complete), None)
    if completed == len(items):
        state = "complete"
    elif completed >= 6:
        state = "in_progress"
    else:
        state = "needs_setup"
    return {
        "schema_version": "2.7",
        "state": state,
        "completed": completed,
        "total": len(items),
        "next_section": next_item.section if next_item else "",
        "items": [item.to_dict() for item in items],
        "public_safe_summary": f"pilot onboarding {completed}/{len(items)} section(s) complete",
    }


def render_onboarding_plan(repo_root: Path, *, profile: str = "github-mcp-ci") -> str:
    """Render a guided Markdown onboarding plan."""
    if profile not in PROFILE_NOTES:
        known = ", ".join(sorted(PROFILE_NOTES))
        raise ValueError(f"unknown onboarding profile {profile!r}; expected one of: {known}")
    status = onboarding_status(repo_root)
    items = build_checklist_items(repo_root)
    lines = [
        "# Production Pilot Runtime onboarding plan",
        "",
        f"Profile: `{profile}`",
        "",
        PROFILE_NOTES[profile],
        "",
        f"Current status: **{status['state']}** "
        f"({status['completed']}/{status['total']} complete)",
        "",
        "## Guided steps",
        "",
    ]
    for index, item in enumerate(items, start=1):
        marker = "✓" if item.complete else "□"
        lines.extend([
            f"{index}. [{marker}] **{item.section}** — {item.detail}",
            "",
            f"   Suggested command: `{item.command}`",
            "",
        ])
    lines.extend([
        "## Next command",
        "",
        (
            "All onboarding sections are complete."
            if not status["next_section"]
            else f"Focus next on **{status['next_section']}**."
        ),
    ])
    return "\n".join(lines) + "\n"


def render_checklist(repo_root: Path) -> str:
    """Render the onboarding checklist as Markdown."""
    items = build_checklist_items(repo_root)
    status = onboarding_status(repo_root)
    lines = [
        "# Production Pilot Runtime onboarding checklist",
        "",
        f"Status: **{status['state']}** ({status['completed']}/{status['total']} complete)",
        "",
    ]
    for item in items:
        box = "x" if item.complete else " "
        lines.append(f"- [{box}] **{item.section}** — {item.detail}")
    return "\n".join(lines) + "\n"


def write_onboarding_plan(repo_root: Path, out: Path, *, profile: str = "github-mcp-ci") -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_onboarding_plan(repo_root, profile=profile), encoding="utf-8")


def write_checklist(repo_root: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_checklist(repo_root), encoding="utf-8")
