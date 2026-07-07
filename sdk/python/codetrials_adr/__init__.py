"""CodeTrials Agent Detection & Response SDK (Python).

Drive the ADR flow against a local/self-hosted CodeTrials ADR API: ingest telemetry, build
sessions, list/run detections, correlate, list incidents, score risk, investigate, plan and run
response, and fetch/verify the proof.

    from codetrials_adr import AdrClient

    client = AdrClient(base_url="http://localhost:8080")
    client.ingest_adr_telemetry()
    client.build_adr_sessions()
    client.run_adr_detections()
    client.correlate_adr_detections()
    incidents = client.list_adr_incidents()

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
operations are local/fixture-based; there is no real enforcement and no real network access.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class AdrSDKError(RuntimeError):
    pass


class AdrClient:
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

    def ingest_adr_telemetry(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/ingest"))

    def build_adr_sessions(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/sessions/build"))

    def list_adr_sessions(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/adr/v1/sessions"))

    def get_adr_session(self, session_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/adr/v1/sessions/{session_id}"))

    def list_adr_detections(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/adr/v1/detections"))

    def run_adr_detections(self, profile: str = "github-mcp-ci") -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/detect", {"profile": profile}))

    def correlate_adr_detections(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/correlate"))

    def list_adr_incidents(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/adr/v1/incidents"))

    def get_adr_incident(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/adr/v1/incidents/{incident_id}"))

    def score_adr_risk(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/score"))

    def investigate_adr_incident(self, incident_id: str = "incident_001") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/adr/v1/investigate", {"incident_id": incident_id}))

    def plan_adr_response(self, incident_id: str = "incident_001") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/adr/v1/response-plan", {"incident_id": incident_id}))

    def run_adr_response(
        self, incident_id: str = "incident_001", *, confirm: bool = False
    ) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/adr/v1/respond", {"incident_id": incident_id, "confirm": confirm}))

    def get_adr_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/adr/v1/proofs/{proof_id}"))

    def verify_adr_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/adr/v1/proofs/latest/verify", proof))

    def get_adr_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/adr/v1/metrics"))


__all__ = ["AdrClient", "AdrSDKError"]
