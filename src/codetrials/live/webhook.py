"""Source-free GitHub webhook verification and fixture replay for v3.4 live pilots."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from codetrials.change.common import find_forbidden_keys, hash_obj, sha
from codetrials.integrations.github_app.webhooks import verify_signature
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

WebhookStatus = Literal["valid", "invalid", "missing"]
DedupStatus = Literal["new", "duplicate", "not_checked"]


@dataclass(frozen=True, slots=True)
class WebhookReceiverState:
    schema_version: str
    status: Literal["running", "stopped"]
    host: str
    port: int
    endpoint: str
    local_only: bool
    external_calls: bool
    updated_at: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json_hash(value: object) -> str:
    return hash_obj(value)


def _source_free_assert(payload: Mapping[str, object], *, source: str) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: output contains secret-like values")


def _read_json(path: Path) -> dict[str, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return cast("dict[str, object]", payload)


def _headers_lower(headers: dict[str, object]) -> dict[str, str]:
    return {str(key).lower(): str(value) for key, value in headers.items()}


def _event_category(event: str) -> str:
    return event if event in SUPPORTED_EVENTS else "unknown"


def _signature_status(secret: str | None, body: bytes, signature: str | None) -> WebhookStatus:
    if not signature:
        return "missing"
    if not secret:
        return "missing"
    return "valid" if verify_signature(secret, body, signature) else "invalid"


def _reason_codes(status: WebhookStatus, *, replay: bool = False) -> list[str]:
    if replay:
        return ["LIVE_WEBHOOK_REPLAY_READY", "LIVE_WEBHOOK_EVENT_NORMALIZED"]
    if status == "valid":
        return ["LIVE_WEBHOOK_SIGNATURE_VALID"]
    if status == "missing":
        return ["LIVE_GITHUB_SECRET_MISSING", "LIVE_WEBHOOK_SIGNATURE_INVALID"]
    return ["LIVE_WEBHOOK_SIGNATURE_INVALID"]


def verify_request(
    *,
    headers: dict[str, object],
    body: bytes,
    secret: str | None,
    dedup_state_path: Path | None = None,
) -> dict[str, object]:
    """Verify one GitHub webhook request without persisting the raw body or secret."""
    normalized_headers = _headers_lower(headers)
    event = normalized_headers.get("x-github-event", "unknown")
    delivery = normalized_headers.get("x-github-delivery", "")
    signature = normalized_headers.get("x-hub-signature-256")
    delivery_hash = sha(delivery) if delivery else sha(body.hex())
    status = _signature_status(secret, body, signature)
    dedup_status = (
        _dedup_status(dedup_state_path, delivery_hash) if status == "valid" else "not_checked"
    )
    result: dict[str, object] = {
        "schema_version": "3.4",
        "state": "webhook_verified" if status == "valid" else "webhook_invalid",
        "delivery_hash": delivery_hash,
        "event_category": _event_category(event),
        "signature_status": status,
        "timestamp_bucket": "request",
        "dedup_status": dedup_status,
        "body_hash": sha(body.decode("utf-8", errors="replace")),
        "secret_persisted": False,
        "body_persisted": False,
        "label": "pilot_candidate",
        "reason_codes": _reason_codes(status),
    }
    _source_free_assert(result, source="webhook-verification.json")
    return result


def verify_fixture(path: Path, *, dedup_state_path: Path | None = None) -> dict[str, object]:
    """Verify a signed fixture. Fixtures may contain raw body/secret; outputs never do."""
    fixture = _read_json(path)
    secret = fixture.get("secret")
    body_value = fixture.get("body")
    headers = fixture.get("headers")
    typed_headers = cast("dict[str, object]", headers) if isinstance(headers, dict) else {}
    if "event" in fixture and "x-github-event" not in _headers_lower(typed_headers):
        typed_headers["X-GitHub-Event"] = str(fixture.get("event"))
    if "delivery_id" in fixture and "x-github-delivery" not in _headers_lower(typed_headers):
        typed_headers["X-GitHub-Delivery"] = str(fixture.get("delivery_id"))
    if "signature" in fixture and "x-hub-signature-256" not in _headers_lower(typed_headers):
        typed_headers["X-Hub-Signature-256"] = str(fixture.get("signature"))
    if isinstance(body_value, str):
        body = body_value.encode("utf-8")
    else:
        payload = fixture.get("payload", {})
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return verify_request(
        headers=typed_headers,
        body=body,
        secret=secret if isinstance(secret, str) else None,
        dedup_state_path=dedup_state_path,
    )


def verify_files(
    *,
    headers_path: Path,
    body_path: Path,
    secret_env: str = "CODETRIALS_GITHUB_WEBHOOK_SECRET",
    dedup_state_path: Path | None = None,
) -> dict[str, object]:
    """Verify request JSON files using a secret from the environment."""
    headers = _read_json(headers_path)
    body = body_path.read_bytes()
    return verify_request(
        headers=headers,
        body=body,
        secret=os.environ.get(secret_env),
        dedup_state_path=dedup_state_path,
    )


def _dedup_status(path: Path | None, delivery_hash: str) -> DedupStatus:
    if path is None:
        return "not_checked"
    seen: set[str] = set()
    if path.is_file():
        payload = _read_json(path)
        raw_seen = payload.get("delivery_hashes", [])
        if isinstance(raw_seen, list):
            seen = {str(item) for item in cast("list[object]", raw_seen)}
    status: DedupStatus = "duplicate" if delivery_hash in seen else "new"
    seen.add(delivery_hash)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"schema_version": "3.4", "delivery_hashes": sorted(seen)}, indent=2) + "\n",
        encoding="utf-8",
    )
    return status


def start_receiver(out: Path, *, host: str = "127.0.0.1", port: int = 8765) -> WebhookReceiverState:
    """Record a local-only receiver scaffold state without opening network sockets in tests."""
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("live webhook receiver must bind to 127.0.0.1/localhost by default")
    state = WebhookReceiverState(
        schema_version="3.4",
        status="running",
        host=host,
        port=port,
        endpoint=f"http://{host}:{port}/codetrials/live/webhook",
        local_only=True,
        external_calls=False,
        updated_at=_now(),
        reason_codes=("LIVE_WEBHOOK_REPLAY_READY",),
    )
    write_state(out, state)
    return state


def write_state(path: Path, state: WebhookReceiverState) -> None:
    payload = state.to_dict()
    _source_free_assert(payload, source="webhook-state.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_state(path: Path) -> WebhookReceiverState:
    payload = _read_json(path)
    status = payload.get("status")
    if status not in {"running", "stopped"}:
        raise ValueError("webhook state status must be running or stopped")
    return WebhookReceiverState(
        schema_version=str(payload.get("schema_version", "3.4")),
        status=cast("Literal['running', 'stopped']", status),
        host=str(payload.get("host", "127.0.0.1")),
        port=int(str(payload.get("port", 8765))),
        endpoint=str(payload.get("endpoint", "http://127.0.0.1:8765/codetrials/live/webhook")),
        local_only=bool(payload.get("local_only", True)),
        external_calls=bool(payload.get("external_calls", False)),
        updated_at=str(payload.get("updated_at", "")),
        reason_codes=tuple(
            str(code) for code in cast("list[object]", payload.get("reason_codes", []))
        ),
    )


def stop_receiver(path: Path, *, confirm: bool = False) -> WebhookReceiverState:
    if not confirm:
        raise ValueError("stopping the live webhook receiver requires --confirm")
    state = load_state(path)
    stopped = WebhookReceiverState(
        schema_version=state.schema_version,
        status="stopped",
        host=state.host,
        port=state.port,
        endpoint=state.endpoint,
        local_only=True,
        external_calls=False,
        updated_at=_now(),
        reason_codes=state.reason_codes,
    )
    write_state(path, stopped)
    return stopped


def replay_fixture(path: Path) -> dict[str, object]:
    """Replay a fixture into an early source-free normalized live event."""
    fixture = _read_json(path)
    payload = _fixture_payload(fixture)
    headers = cast("dict[str, object]", fixture.get("headers", {})) if isinstance(
        fixture.get("headers"), dict) else {}
    event = str(fixture.get("event") or _headers_lower(headers).get("x-github-event") or
                payload.get("event_type") or "unknown")
    action = str(payload.get("action", fixture.get("action", "unknown")))
    delivery = str(fixture.get("delivery_id") or _headers_lower(headers).get("x-github-delivery") or
                   payload.get("delivery_id") or _json_hash(payload))
    normalized: dict[str, object] = {
        "schema_version": "3.4",
        "generated_at": _now(),
        "state": "webhook_normalized",
        "label": "pilot_candidate",
        "delivery_hash": sha(delivery),
        "event_category": _event_category(event),
        "action_category": action if action else "unknown",
        "installation_hash": _nested_hash(payload, ("installation", "id")),
        "repository_hash": _nested_hash(payload, ("repository", "id")),
        "pr_hash": _nested_hash(payload, ("pull_request", "id")),
        "sender_category": _sender_category(payload),
        "agent_signal_bucket": _agent_signal(payload),
        "ci_status_bucket": _ci_status(payload, event),
        "review_status_bucket": _review_status(payload, event),
        "changed_surface_bucket": _changed_surface(payload),
        "comment_presence_bucket": "present" if event == "issue_comment" else "absent",
        "linked_artifact_hashes": [_json_hash(payload)],
        "reason_codes": _reason_codes("valid", replay=True),
    }
    _source_free_assert(normalized, source="normalized-event.json")
    return normalized


def _fixture_payload(fixture: dict[str, object]) -> dict[str, object]:
    payload = fixture.get("payload")
    if isinstance(payload, dict):
        return cast("dict[str, object]", payload)
    body = fixture.get("body")
    if isinstance(body, str):
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return cast("dict[str, object]", parsed)
    return fixture


def _nested_hash(payload: dict[str, object], keys: tuple[str, str]) -> str:
    current = payload.get(keys[0])
    if isinstance(current, dict):
        value = cast("dict[str, object]", current).get(keys[1])
        if value is not None:
            return sha(str(value))
    return "unknown"


def _sender_category(payload: dict[str, object]) -> str:
    sender = payload.get("sender")
    if isinstance(sender, dict):
        sender_type = str(cast("dict[str, object]", sender).get("type", "unknown")).lower()
        if sender_type == "bot":
            return "bot"
        if sender_type == "user":
            return "human"
    return "unknown"


def _agent_signal(payload: dict[str, object]) -> str:
    if bool(payload.get("agent_authored")):
        return "agent_authored"
    if _sender_category(payload) == "bot":
        return "bot_signal"
    return "unknown"


def _ci_status(payload: dict[str, object], event: str) -> str:
    if event not in {"check_suite", "check_run", "workflow_run"}:
        return "not_applicable"
    conclusion = str(payload.get("conclusion") or payload.get("status") or "unknown").lower()
    if conclusion in {"success", "completed"}:
        return "passed"
    if conclusion in {"failure", "timed_out", "cancelled"}:
        return "failed"
    return "unknown"


def _review_status(payload: dict[str, object], event: str) -> str:
    if event != "pull_request_review":
        return "not_applicable"
    review = payload.get("review")
    if isinstance(review, dict):
        return str(cast("dict[str, object]", review).get("state", "unknown")).lower()
    return "unknown"


def _changed_surface(payload: dict[str, object]) -> str:
    changed = payload.get("changed_files")
    try:
        count = int(str(changed)) if changed is not None else 0
    except (TypeError, ValueError):
        count = 0
    if count == 0:
        return "unknown"
    if count <= 3:
        return "small"
    if count <= 12:
        return "medium"
    return "large"
