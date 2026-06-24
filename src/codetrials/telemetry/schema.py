"""Schema and field whitelist for privacy-safe, opt-in telemetry.

Telemetry is anonymous and opt-in. It carries *only* the fields below — never
source code, diffs, prompts, logs, secrets, file paths, repo names, usernames,
or organization names. The allowlist is enforced at build time.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# The only event names we ever emit.
ALLOWED_EVENTS: frozenset[str] = frozenset(
    {
        "install_started",
        "init_completed",
        "suite_validated",
        "run_completed",
        "report_exported",
        "github_action_used",
        "policy_blocked",
        "dashboard_opened",
        "error_category",
    }
)

# The only payload fields we ever send.
ALLOWED_FIELDS: frozenset[str] = frozenset(
    {
        "event",
        "anonymous_install_id",
        "codetrials_version",
        "os",
        "python_version",
        "command_name",
        "outcome",
        "duration_bucket",
        "feature_flags",
    }
)

# Fields that must never appear; their presence is a hard error.
FORBIDDEN_FIELDS: frozenset[str] = frozenset(
    {
        "repo",
        "repo_name",
        "file_path",
        "path",
        "diff",
        "patch",
        "prompt",
        "logs",
        "log",
        "secret",
        "secrets",
        "agent_output",
        "output",
        "user_email",
        "email",
        "github_username",
        "username",
        "organization_name",
        "org",
    }
)


def _empty_flags() -> tuple[str, ...]:
    return ()


@dataclass(frozen=True, slots=True)
class TelemetryEvent:
    """An anonymous product-telemetry event."""

    event: str
    anonymous_install_id: str
    codetrials_version: str
    os: str
    python_version: str
    command_name: str
    outcome: str = "success"
    duration_bucket: str | None = None
    feature_flags: tuple[str, ...] = field(default_factory=_empty_flags)


def duration_bucket(seconds: float) -> str:
    """Bucket a duration so exact timings are never sent."""
    if seconds < 1:
        return "<1s"
    if seconds < 5:
        return "1-5s"
    if seconds < 30:
        return "5-30s"
    if seconds < 120:
        return "30s-2m"
    return ">2m"
