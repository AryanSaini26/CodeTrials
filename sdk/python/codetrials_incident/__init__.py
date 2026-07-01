"""CodeTrials AI Change Incident Forensics SDK (Python).

Drive the local incident-forensics loop: ingest a public-safe incident signal, link release
evidence, build timeline/graph/attribution/recovery artifacts, generate a postmortem, and
verify the public proof.

    from codetrials_incident import IncidentClient

    client = IncidentClient(base_url="http://localhost:8765")
    ingested = client.ingest_incident(signal_payload)
    incident_id = ingested["incident"]["incident_id"]
    client.link_incident_to_release(incident_id, release_payload)
    client.build_incident_timeline(incident_id)
    client.build_causal_graph(incident_id)
    client.analyze_ai_change_attribution(incident_id)
    client.generate_recovery_plan(incident_id)
    client.generate_postmortem(incident_id)
    proof = client.get_incident_proof(incident_id)
    assert client.verify_incident_proof(proof["proof"]["proof_id"])["verified"]

Responses are API-redacted and public-safe; raw telemetry, logs, private refs, source, and
secrets are not returned by the v1 incident API.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class IncidentSDKError(RuntimeError):
    pass


class IncidentClient:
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

    def ingest_incident(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/incidents/v1/ingest", payload))

    def list_incidents(self) -> list[dict[str, object]]:
        response = cast("dict[str, object]", self._get("/api/incidents/v1/incidents"))
        return cast("list[dict[str, object]]", response.get("incidents", []))

    def get_incident(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/incidents/v1/incidents/{incident_id}"))

    def link_incident_to_release(
        self,
        incident_id: str,
        release: dict[str, object] | list[dict[str, object]],
    ) -> dict[str, object]:
        payload: dict[str, object] = (
            {"releases": release} if isinstance(release, list) else {"release": release}
        )
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/link-release", payload))

    def build_incident_timeline(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/timeline"))

    def build_causal_graph(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/causal-graph"))

    def analyze_ai_change_attribution(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/attribution"))

    def generate_recovery_plan(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/recovery-plan"))

    def generate_postmortem(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/incidents/{incident_id}/postmortem"))

    def get_incident_proof(self, incident_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/incidents/v1/incidents/{incident_id}/proof"))

    def verify_incident_proof(self, proof_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/incidents/v1/proofs/{proof_id}/verify"))

    def get_incident_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/incidents/v1/metrics"))


__all__ = ["IncidentClient", "IncidentSDKError"]
