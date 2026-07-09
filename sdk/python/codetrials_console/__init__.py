"""CodeTrials Unified Console SDK (Python).

Drive the unified console against a local/self-hosted CodeTrials Console API: build and validate the
console state, read setup/sessions/incidents/trust/evidence slices, verify linked proofs, and fetch
recommended actions.

    from codetrials_console import ConsoleClient

    client = ConsoleClient(base_url="http://localhost:8080")
    client.build_console_state()
    setup = client.get_console_setup()

Responses carry only categories, buckets, hashes, reason codes, and signatures. All operations are
local/fixture-based; there is no third-party network access.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class ConsoleSDKError(RuntimeError):
    pass


class ConsoleClient:
    def __init__(self, base_url: str, token: str | None = None) -> None:
        self.base_url = base_url
        self.token = token

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}{path}"

    def _get(self, path: str) -> object:
        request = urllib.request.Request(self._url(path), method="GET")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    def _post(self, path: str, payload: dict[str, object] | None = None) -> object:
        data = json.dumps(payload or {}).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    # --- operations -----------------------------------------------------------

    def init_console(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/console/v1/state/build"))

    def build_console_state(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/console/v1/state/build"))

    def validate_console_state(self, state: dict[str, object] | None = None) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/console/v1/state/validate", state or {}))

    def get_console_setup(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/setup"))

    def list_console_sessions(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/sessions"))

    def get_console_session(self, session_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/console/v1/sessions/{session_id}"))

    def list_console_incidents(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/incidents"))

    def get_console_incident(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/console/v1/incidents/{incident_id}"))

    def get_console_trust(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/trust"))

    def get_console_evidence(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/evidence"))

    def verify_console_linked_proofs(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/console/v1/proofs/verify-linked"))

    def get_console_recommended_actions(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/console/v1/recommended-actions"))


__all__ = ["ConsoleClient", "ConsoleSDKError"]
