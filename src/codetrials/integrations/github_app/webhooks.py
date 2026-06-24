"""GitHub App webhook signature verification and event parsing."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import cast

# Events the app reacts to.
HANDLED_EVENTS: frozenset[str] = frozenset(
    {
        "pull_request",
        "issue_comment",
        "check_suite",
    }
)


@dataclass(frozen=True, slots=True)
class WebhookEvent:
    event_type: str
    action: str | None
    payload: dict[str, object]


def verify_signature(secret: str, body: bytes, signature_header: str | None) -> bool:
    """Verify an ``X-Hub-Signature-256`` header against the request body."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = signature_header.removeprefix("sha256=")
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, digest)


def parse_event(event_type: str, payload: dict[str, object]) -> WebhookEvent:
    """Build a normalized event from a webhook type and payload."""
    action = payload.get("action")
    return WebhookEvent(
        event_type=event_type,
        action=str(action) if isinstance(action, str) else None,
        payload=payload,
    )


def pull_request_url(payload: dict[str, object]) -> str | None:
    """Extract the PR HTML URL from a pull_request or issue_comment payload."""
    pull = payload.get("pull_request")
    if isinstance(pull, dict):
        url = cast("dict[str, object]", pull).get("html_url")
        if isinstance(url, str):
            return url
    issue = payload.get("issue")
    if isinstance(issue, dict):
        record = cast("dict[str, object]", issue)
        if "pull_request" in record:
            url = record.get("html_url")
            if isinstance(url, str):
                return url
    return None
