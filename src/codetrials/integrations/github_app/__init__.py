"""GitHub App integration: webhooks, checks, comments, and command routing."""

from codetrials.integrations.github_app.checks import CheckRun, build_check_run
from codetrials.integrations.github_app.commands import (
    KNOWN_COMMANDS,
    ParsedCommand,
    parse_comment_command,
)
from codetrials.integrations.github_app.comments import build_app_comment
from codetrials.integrations.github_app.handler import AppAction, handle_event
from codetrials.integrations.github_app.installation import (
    Installation,
    parse_installation,
)
from codetrials.integrations.github_app.webhooks import (
    HANDLED_EVENTS,
    WebhookEvent,
    parse_event,
    pull_request_url,
    verify_signature,
)

__all__ = [
    "HANDLED_EVENTS",
    "KNOWN_COMMANDS",
    "AppAction",
    "CheckRun",
    "Installation",
    "ParsedCommand",
    "WebhookEvent",
    "build_app_comment",
    "build_check_run",
    "handle_event",
    "parse_comment_command",
    "parse_event",
    "parse_installation",
    "pull_request_url",
    "verify_signature",
]
