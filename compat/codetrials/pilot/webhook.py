"""Fixture-mode webhook receiver state for Production Pilot Runtime."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from codetrials.integrations.github_app.webhooks import verify_signature

WebhookMode = Literal["fixture"]


@dataclass(frozen=True, slots=True)
class WebhookState:
    version: str
    mode: WebhookMode
    status: Literal["running", "stopped"]
    endpoint: str
    external_calls: bool
    updated_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def start_receiver(out: Path, *, mode: WebhookMode = "fixture") -> WebhookState:
    if mode != "fixture":
        raise ValueError("only fixture webhook mode is supported for v2.7")
    state = WebhookState(
        version="2.7",
        mode=mode,
        status="running",
        endpoint="fixture://codetrials/pilot/github-webhook",
        external_calls=False,
        updated_at=_now(),
    )
    write_state(out, state)
    return state


def write_state(path: Path, state: WebhookState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_state(path: Path) -> WebhookState:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("webhook state must be a JSON object")
    return state_from_dict(cast("dict[str, object]", payload))


def state_from_dict(payload: dict[str, object]) -> WebhookState:
    mode = payload.get("mode")
    status = payload.get("status")
    if mode != "fixture":
        raise ValueError("webhook state mode must be fixture")
    if status not in ("running", "stopped"):
        raise ValueError("webhook state status must be running or stopped")
    return WebhookState(
        version=str(payload.get("version", "2.7")),
        mode="fixture",
        status=status,
        endpoint=str(payload.get("endpoint", "fixture://codetrials/pilot/github-webhook")),
        external_calls=bool(payload.get("external_calls", False)),
        updated_at=str(payload.get("updated_at", "")),
    )


def stop_receiver(path: Path, *, confirm: bool = False) -> WebhookState:
    if not confirm:
        raise ValueError("stopping the webhook receiver requires --confirm")
    state = load_state(path)
    stopped = WebhookState(
        version=state.version,
        mode=state.mode,
        status="stopped",
        endpoint=state.endpoint,
        external_calls=False,
        updated_at=_now(),
    )
    write_state(path, stopped)
    return stopped


def verify_signature_fixture(path: Path) -> dict[str, object]:
    fixture = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(fixture, dict):
        raise ValueError("signature fixture must be a JSON object")
    payload = cast("dict[str, object]", fixture)
    secret = payload.get("secret")
    body = payload.get("body")
    signature = payload.get("signature")
    event = payload.get("event")
    if not isinstance(secret, str) or not isinstance(body, str) or not isinstance(signature, str):
        raise ValueError("signature fixture requires secret, body, and signature strings")
    valid = verify_signature(secret, body.encode("utf-8"), signature)
    return {
        "valid": valid,
        "event": event if isinstance(event, str) else "unknown",
        "signature_algorithm": "sha256",
        "fixture": str(path),
        "redacted": True,
        "secret_persisted": False,
        "body_persisted": False,
    }


def write_signature_check(path: Path, result: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
