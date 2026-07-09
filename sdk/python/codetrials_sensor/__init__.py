"""CodeTrials Agent Telemetry Sensor Runtime SDK (Python).

Drive the source-free sensor pipeline against a local/self-hosted CodeTrials Sensor API: export the
telemetry schema, ingest GitHub/MCP/CI/local-agent events, normalize, check privacy, store, export,
replay, feed downstream systems, and fetch/verify the proof.

    from codetrials_sensor import SensorClient

    client = SensorClient(base_url="http://localhost:8080")
    client.init_sensor()
    schema = client.export_sensor_schema()
    events = client.ingest_sensor_github_event({"events": [...]})

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures — never
source code, prompts, diffs, logs, or secrets. All operations are local/fixture-based; there is no
network access to third parties.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class SensorSDKError(RuntimeError):
    pass


class SensorClient:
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

    def init_sensor(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/init"))

    def get_sensor_status(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/sensor/v1/status"))

    def export_sensor_schema(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/sensor/v1/schema"))

    def validate_sensor_schema(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/sensor/v1/schema"))

    def ingest_sensor_github_event(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/github/events", payload))

    def ingest_sensor_mcp_event(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/mcp/events", payload))

    def ingest_sensor_ci_event(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/ci/events", payload))

    def ingest_sensor_local_agent_event(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/local-agent/events", payload))

    def normalize_sensor_telemetry(self, sources: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/sensor/v1/normalize", {"sources": sources}))

    def check_sensor_privacy(self, events: list[dict[str, object]]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/sensor/v1/privacy/check", {"events": events}))

    def store_sensor_events(self, events: list[dict[str, object]]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/store", {"events": events}))

    def export_sensor_events(
        self, events: list[dict[str, object]], fmt: str = "jsonl"
    ) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/sensor/v1/export", {"events": events, "format": fmt}))

    def replay_sensor_events(
        self, events: list[dict[str, object]], target: str | None = None
    ) -> dict[str, object]:
        payload: dict[str, object] = {"events": events}
        if target is not None:
            payload["target"] = target
        return cast("dict[str, object]", self._post("/api/sensor/v1/replay", payload))

    def feed_sensor_target(
        self, target: str, events: list[dict[str, object]]
    ) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/sensor/v1/feed/{target}", {"events": events}))

    def get_sensor_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/sensor/v1/proofs/{proof_id}"))

    def verify_sensor_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/sensor/v1/proofs/latest/verify", proof))

    def get_sensor_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/sensor/v1/metrics"))


__all__ = ["SensorClient", "SensorSDKError"]
