"""Opt-in telemetry client: config, preview, and (no-op by default) emit."""

from __future__ import annotations

import json
import platform
import sys
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.telemetry.redaction import event_payload
from codetrials.telemetry.schema import TelemetryEvent

# A sender takes a sanitized payload and delivers it; default is a no-op.
Sender = Callable[[dict[str, object]], None]


def _default_config_dir() -> Path:
    return Path.home() / ".codetrials"


class TelemetryClient:
    """Manages opt-in state and emits anonymous events when enabled."""

    def __init__(
        self, config_dir: Path | None = None, *, sender: Sender | None = None
    ) -> None:
        self.config_path = (config_dir or _default_config_dir()) / "telemetry.json"
        self._sender = sender

    # -- configuration ---------------------------------------------------
    def _load(self) -> dict[str, object]:
        if not self.config_path.is_file():
            return {}
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _save(self, config: dict[str, object]) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    @property
    def enabled(self) -> bool:
        return bool(self._load().get("enabled", False))

    def install_id(self) -> str:
        config = self._load()
        existing = config.get("anonymous_install_id")
        if isinstance(existing, str) and existing:
            return existing
        new_id = f"anon-{uuid.uuid4().hex}"
        config["anonymous_install_id"] = new_id
        self._save(config)
        return new_id

    def enable(self) -> None:
        config = self._load()
        config["enabled"] = True
        config.setdefault("anonymous_install_id", f"anon-{uuid.uuid4().hex}")
        self._save(config)

    def disable(self) -> None:
        config = self._load()
        config["enabled"] = False
        self._save(config)

    # -- events ----------------------------------------------------------
    def build_event(
        self,
        event: str,
        *,
        command_name: str,
        outcome: str = "success",
        duration_bucket: str | None = None,
        feature_flags: tuple[str, ...] = (),
    ) -> TelemetryEvent:
        return TelemetryEvent(
            event=event,
            anonymous_install_id=self.install_id(),
            codetrials_version=__version__,
            os=platform.system().lower() or "unknown",
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
            command_name=command_name,
            outcome=outcome,
            duration_bucket=duration_bucket,
            feature_flags=feature_flags,
        )

    def preview(self) -> dict[str, object]:
        """Return the exact payload an example event would send."""
        event = self.build_event(
            "run_completed", command_name="run", duration_bucket="5-30s"
        )
        return event_payload(event)

    def emit(self, event: TelemetryEvent) -> bool:
        """Send an event if telemetry is enabled. Returns True if sent."""
        if not self.enabled:
            return False
        payload = event_payload(event)
        if self._sender is not None:
            self._sender(payload)
        return True
