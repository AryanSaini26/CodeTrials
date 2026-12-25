"""Dispatch a parsed webhook event to a CodeTrials action."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.integrations.github_app.commands import (
    ParsedCommand,
    parse_comment_command,
)
from codetrials.integrations.github_app.webhooks import WebhookEvent, pull_request_url

_PR_ACTIONS = frozenset({"opened", "synchronize", "reopened"})


@dataclass(frozen=True, slots=True)
class AppAction:
    kind: str  # "evaluate_pr", "run_command", or "ignore"
    pr_url: str | None = None
    command: ParsedCommand | None = None
    reason: str = ""


def handle_event(event: WebhookEvent) -> AppAction:
    """Decide what CodeTrials should do for a webhook event."""
    if event.event_type == "pull_request" and event.action in _PR_ACTIONS:
        return AppAction(
            kind="evaluate_pr",
            pr_url=pull_request_url(event.payload),
            reason=f"pull_request.{event.action}",
        )
    if event.event_type == "check_suite" and event.action == "requested":
        return AppAction(
            kind="evaluate_pr",
            pr_url=pull_request_url(event.payload),
            reason="check_suite.requested",
        )
    if event.event_type == "issue_comment" and event.action == "created":
        body = _comment_body(event.payload)
        command = parse_comment_command(body) if body else None
        if command is not None and command.recognized and pull_request_url(event.payload):
            return AppAction(
                kind="run_command",
                pr_url=pull_request_url(event.payload),
                command=command,
                reason=f"/codetrials {command.name}",
            )
        return AppAction(kind="ignore", reason="no recognized command")
    return AppAction(kind="ignore", reason=f"unhandled {event.event_type}.{event.action}")


def _comment_body(payload: dict[str, object]) -> str | None:
    comment = payload.get("comment")
    if isinstance(comment, dict):
        body = cast("dict[str, object]", comment).get("body")
        if isinstance(body, str):
            return body
    return None
