"""Source-free GitHub event normalization for the v3.4 live bridge."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj, sha
from codetrials.risk import scan_and_redact

SUPPORTED_EVENTS: frozenset[str] = frozenset({
    "pull_request",
    "pull_request_review",
    "check_suite",
    "check_run",
    "workflow_run",
    "push",
    "issue_comment",
})

RAW_PRIVATE_KEYS: frozenset[str] = frozenset({
    "body",
    "base_ref",
    "clone_url",
    "diff",
    "email",
    "file_path",
    "filename",
    "full_name",
    "head_ref",
    "html_url",
    "login",
    "name",
    "patch",
    "path",
    "pr_body",
    "raw_diff",
    "ref",
    "title",
    "url",
})


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def read_fixture(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{path}: GitHub event fixture must be a JSON object")
    return cast("dict[str, object]", value)


def normalize_fixture(path: Path) -> dict[str, object]:
    return normalize_envelope(read_fixture(path), source=str(path))


def normalize_envelope(
    envelope: Mapping[str, object],
    *,
    source: str = "github-event",
) -> dict[str, object]:
    headers = _headers(envelope.get("headers"))
    payload = _payload(envelope)
    event = str(envelope.get("event") or headers.get("x-github-event") or payload.get("event_type")
                or "unknown")
    delivery = str(envelope.get("delivery_id") or headers.get("x-github-delivery") or
                   payload.get("delivery_id") or hash_obj(payload))
    return normalize_payload(
        payload,
        event=event,
        delivery_id=delivery,
        source=source,
    )


def normalize_payload(
    payload: Mapping[str, object],
    *,
    event: str,
    delivery_id: str,
    source: str = "github-event",
) -> dict[str, object]:
    private_keys = _raw_private_keys(payload)
    if private_keys:
        raise ValueError(f"{source}: raw private GitHub payload fields rejected: "
                         f"{', '.join(sorted(private_keys))}")
    event_category = event if event in SUPPORTED_EVENTS else "unknown"
    action = str(payload.get("action", "unknown"))
    normalized: dict[str, object] = {
        "schema_version": "3.4",
        "generated_at": _now(),
        "state": "webhook_normalized" if event_category != "unknown" else "webhook_invalid",
        "label": "pilot_candidate",
        "delivery_hash": sha(delivery_id),
        "event_category": event_category,
        "action_category": action or "unknown",
        "installation_hash": _nested_hash(payload, ("installation", "id")),
        "repository_hash": _nested_hash(payload, ("repository", "id")),
        "pr_hash": _pr_hash(payload, event_category, delivery_id),
        "sender_category": _sender_category(payload),
        "agent_signal_bucket": _agent_signal(payload),
        "ci_status_bucket": _ci_status(payload, event_category),
        "review_status_bucket": _review_status(payload, event_category),
        "changed_surface_bucket": _changed_surface(payload),
        "comment_presence_bucket": "present" if event_category == "issue_comment" else "absent",
        "linked_artifact_hashes": [hash_obj(payload)],
        "reason_codes": _reason_codes(event_category),
    }
    _assert_source_free(normalized, source="normalized-event.json")
    return normalized


def _payload(envelope: Mapping[str, object]) -> dict[str, object]:
    raw = envelope.get("payload")
    if isinstance(raw, dict):
        return cast("dict[str, object]", raw)
    body = envelope.get("body")
    if isinstance(body, str):
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return cast("dict[str, object]", parsed)
    return dict(envelope)


def _headers(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {str(key).lower(): str(value) for key, value in cast("dict[str, object]", raw).items()}


def _raw_private_keys(value: object, *, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, nested in cast("dict[object, object]", value).items():
            text = str(key)
            lowered = text.lower()
            dotted = f"{prefix}.{text}" if prefix else text
            if lowered in RAW_PRIVATE_KEYS:
                found.append(dotted)
            found.extend(_raw_private_keys(nested, prefix=dotted))
    elif isinstance(value, list):
        for index, nested in enumerate(cast("list[object]", value)):
            found.extend(_raw_private_keys(nested, prefix=f"{prefix}[{index}]"))
    return found


def _assert_source_free(payload: Mapping[str, object], *, source: str) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: output contains secret-like values")


def _nested_hash(payload: Mapping[str, object], keys: tuple[str, str]) -> str:
    current = payload.get(keys[0])
    if isinstance(current, dict):
        value = cast("dict[str, object]", current).get(keys[1])
        if value is not None:
            return sha(str(value))
    return "unknown"


def _pr_hash(payload: Mapping[str, object], event: str, delivery_id: str) -> str:
    if event in {"pull_request", "pull_request_review"}:
        nested = _nested_hash(payload, ("pull_request", "id"))
        return nested if nested != "unknown" else sha("pr:" + delivery_id)
    issue = payload.get("issue")
    if event == "issue_comment" and isinstance(issue, dict):
        number = cast("dict[str, object]", issue).get("number")
        if number is not None:
            return sha(str(number))
    return sha("event:" + delivery_id)


def _sender_category(payload: Mapping[str, object]) -> str:
    sender = payload.get("sender")
    if isinstance(sender, dict):
        sender_type = str(cast("dict[str, object]", sender).get("type", "unknown")).lower()
        if sender_type == "bot":
            return "bot"
        if sender_type == "user":
            return "human"
    return "unknown"


def _agent_signal(payload: Mapping[str, object]) -> str:
    if bool(payload.get("agent_authored")):
        return "agent_authored"
    if _sender_category(payload) == "bot":
        return "bot_signal"
    return "unknown"


def _ci_status(payload: Mapping[str, object], event: str) -> str:
    if event not in {"check_suite", "check_run", "workflow_run"}:
        return "not_applicable"
    conclusion = str(payload.get("conclusion") or payload.get("status") or "unknown").lower()
    if conclusion in {"success", "completed"}:
        return "passed"
    if conclusion in {"failure", "timed_out", "cancelled"}:
        return "failed"
    if conclusion in {"queued", "in_progress", "requested"}:
        return "pending"
    return "unknown"


def _review_status(payload: Mapping[str, object], event: str) -> str:
    if event != "pull_request_review":
        return "not_applicable"
    review = payload.get("review")
    if isinstance(review, dict):
        state = str(cast("dict[str, object]", review).get("state", "unknown")).lower()
        if state == "approved":
            return "approved"
        if state in {"changes_requested", "commented", "dismissed"}:
            return "changes_requested" if state == "changes_requested" else "pending"
    return "unknown"


def _changed_surface(payload: Mapping[str, object]) -> str:
    changed = payload.get("changed_files")
    try:
        count = int(str(changed)) if changed is not None else 0
    except ValueError:
        count = 0
    if count <= 0:
        return "unknown"
    if count <= 3:
        return "small"
    if count <= 12:
        return "medium"
    return "large"


def _reason_codes(event_category: str) -> list[str]:
    if event_category == "unknown":
        return ["LIVE_WEBHOOK_EVENT_REJECTED"]
    return ["LIVE_WEBHOOK_EVENT_NORMALIZED"]
