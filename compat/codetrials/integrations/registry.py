"""Registry of CodeTrials integrations and their configuration state."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class IntegrationSpec:
    name: str
    category: str
    implemented: bool
    config_env: tuple[str, ...]
    description: str


INTEGRATIONS: dict[str, IntegrationSpec] = {
    "github": IntegrationSpec(
        "github", "scm", True, ("GITHUB_TOKEN",),
        "PR ingestion, checks, and comments.",
    ),
    "gitlab": IntegrationSpec(
        "gitlab", "scm", False, ("GITLAB_TOKEN",), "Merge-request ingestion (stub)."
    ),
    "bitbucket": IntegrationSpec(
        "bitbucket", "scm", False, ("BITBUCKET_TOKEN",), "PR ingestion (stub)."
    ),
    "slack": IntegrationSpec(
        "slack", "alerting", True, ("CODETRIALS_SLACK_WEBHOOK_URL",),
        "Agent-risk alerts via incoming webhook.",
    ),
    "teams": IntegrationSpec(
        "teams", "alerting", True, ("CODETRIALS_TEAMS_WEBHOOK_URL",),
        "Agent-risk alerts via incoming webhook.",
    ),
    "linear": IntegrationSpec(
        "linear", "issue-tracker", True, ("LINEAR_API_TOKEN", "LINEAR_TEAM_ID"),
        "Create issues from findings.",
    ),
    "jira": IntegrationSpec(
        "jira", "issue-tracker", True,
        ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY"),
        "Create issues from findings.",
    ),
    "datadog": IntegrationSpec(
        "datadog", "observability", True, ("DATADOG_API_KEY",),
        "Export redacted events.",
    ),
    "sentry": IntegrationSpec(
        "sentry", "observability", False, ("SENTRY_DSN",), "Error context (stub)."
    ),
    "semgrep": IntegrationSpec(
        "semgrep", "security", False, (), "Import Semgrep findings (stub)."
    ),
    "snyk": IntegrationSpec("snyk", "security", False, ("SNYK_TOKEN",), "Import Snyk (stub)."),
    "socket": IntegrationSpec(
        "socket", "security", False, ("SOCKET_TOKEN",), "Dependency risk (stub)."
    ),
    "buildkite": IntegrationSpec(
        "buildkite", "ci", False, ("BUILDKITE_TOKEN",), "CI events (stub)."
    ),
    "circleci": IntegrationSpec(
        "circleci", "ci", False, ("CIRCLECI_TOKEN",), "CI events (stub)."
    ),
    "vercel": IntegrationSpec("vercel", "deploy", False, ("VERCEL_TOKEN",), "Deploys (stub)."),
    "cloudflare": IntegrationSpec(
        "cloudflare", "deploy", False, ("CLOUDFLARE_API_TOKEN",), "Edge config (stub)."
    ),
}


def list_integrations() -> tuple[IntegrationSpec, ...]:
    return tuple(INTEGRATIONS.values())


def get_integration(name: str) -> IntegrationSpec:
    try:
        return INTEGRATIONS[name]
    except KeyError as error:
        raise ValueError(
            f"unknown integration {name!r}; choose one of: {', '.join(INTEGRATIONS)}"
        ) from error


def _config_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "integrations.json"


def load_config(repo_root: Path) -> dict[str, dict[str, str]]:
    path = _config_path(repo_root)
    if not path.is_file():
        return {}
    try:
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return {}
    out: dict[str, dict[str, str]] = {}
    for key, value in raw.items():
        if isinstance(value, dict):
            out[key] = {str(k): str(v) for k, v in cast("dict[str, object]", value).items()}
    return out


def configure(repo_root: Path, name: str, settings: dict[str, str]) -> None:
    get_integration(name)
    config = load_config(repo_root)
    config[name] = {**config.get(name, {}), **settings}
    path = _config_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


@dataclass(frozen=True, slots=True)
class IntegrationStatus:
    name: str
    implemented: bool
    configured: bool
    missing_env: tuple[str, ...]


def integration_status(repo_root: Path, name: str) -> IntegrationStatus:
    spec = get_integration(name)
    config = load_config(repo_root).get(name, {})
    missing = tuple(env for env in spec.config_env if not os.environ.get(env) and env not in config)
    return IntegrationStatus(
        name=name,
        implemented=spec.implemented,
        configured=bool(config) or all(os.environ.get(env) for env in spec.config_env),
        missing_env=missing,
    )
