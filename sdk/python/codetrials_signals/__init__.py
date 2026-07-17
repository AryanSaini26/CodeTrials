"""CodeTrials Signal Exchange SDK (Python).

Reads transmitter metadata and the event registry, generates and verifies Agent Assurance Events
(as RFC 8417 Security Event Tokens), runs the receiver ingest+apply flow, and reads reports —
either local helpers (``repo_root``) or the ``/api/signals/v1/*`` API (``base_url``). Responses are
source-free (hashes, buckets, categories, reason codes, signature status). No operation makes a live
external call, issues a real credential, or changes a customer system.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class SignalSDKError(RuntimeError):
    """Raised when a Signal SDK operation cannot complete safely."""


class SignalClient:
    """Thin client for the CodeTrials Signal Exchange."""

    def __init__(
        self, *, repo_root: str | Path | None = None, base_url: str | None = None,
        token: str | None = None,
    ) -> None:
        if repo_root is None and base_url is None:
            repo_root = "."
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else None
        self.base_url = base_url.rstrip("/") if base_url else None
        self.token = token

    def _request(self, path: str, method: str, body: object | None = None) -> dict[str, object]:
        data = json.dumps(body if body is not None else {}).encode("utf-8") if (
            method == "POST") else None
        request = urllib.request.Request(f"{self.base_url}{path}", data=data, method=method)
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise SignalSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def transmitter(self) -> dict[str, object]:
        """Return source-free transmitter metadata."""
        if self.base_url:
            return self._request("/api/signals/v1/transmitter", "GET")
        from codetrials.signals.transmitter.metadata import TransmitterMetadata, build_metadata

        return build_metadata(TransmitterMetadata(
            issuer="vendor-a", supported_event_types=(
                "passport-revoked", "evidence-freshness-change", "assurance-objective-change")))

    def event_types(self) -> list[dict[str, object]]:
        """Return the event-type registry."""
        if self.base_url:
            result = self._request("/api/signals/v1/events", "GET")
            events = result.get("event_types")
            return cast("list[dict[str, object]]", events) if isinstance(events, list) else []
        from codetrials.signals.events.registry import EVENT_TYPES

        return [e.to_public_dict() for e in EVENT_TYPES]

    def run_demo(self, scenario: str = "evidence-degrades-after-admission") -> dict[str, object]:
        """Run the north-star signal-exchange demo end to end (local)."""
        if self.base_url:
            return self._request("/api/signals/v1/receiver/apply", "POST", {"scenario": scenario})
        from codetrials.signals.demo import run_demo

        return run_demo(scenario)

    def conformance(self) -> dict[str, object]:
        """Run the conformance + adversarial suites (local)."""
        if self.base_url:
            return self._request("/api/signals/v1/readiness", "GET")
        from codetrials.signals import conformance

        return {"conformance": conformance.run_conformance(),
                "adversarial": conformance.run_adversarial()}


__all__ = ["SignalClient", "SignalSDKError"]
