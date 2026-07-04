"""CodeTrials Agentic WorkGraph SDK (Python).

Drive the WorkGraph flow: create a requirement, analyze impact, compile/simulate/route/run/verify/
integrate a graph, run the release gate, fetch/verify the proof, and compile/match playbooks.

    from codetrials_workgraph import WorkGraphClient

    client = WorkGraphClient(base_url="http://localhost:8099")
    graph = client.compile_workgraph({"text": "Add billing usage limits"})["workgraph"]
    proof = client.get_workgraph_proof()
    assert client.verify_workgraph_proof(proof)["verified"]

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. Running a
graph via the API is fixture-mode only.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class WorkGraphSDKError(RuntimeError):
    pass


class WorkGraphClient:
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

    def create_workgraph_requirement(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/workgraph/v1/requirements", payload))

    def analyze_workgraph_impact(self, requirement: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/workgraph/v1/impact", requirement))

    def compile_workgraph(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/workgraph/v1/compile", payload))

    def validate_workgraph(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/workgraph/v1/graphs/{graph_id}"))

    def simulate_workgraph(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/workgraph/v1/graphs/{graph_id}/simulate"))

    def route_workgraph_nodes(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._post(f"/api/workgraph/v1/graphs/{graph_id}/route"))

    def run_workgraph(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._post(f"/api/workgraph/v1/graphs/{graph_id}/run"))

    def verify_workgraph(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._post(f"/api/workgraph/v1/graphs/{graph_id}/verify"))

    def integrate_workgraph(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/workgraph/v1/graphs/{graph_id}/integrate"))

    def run_workgraph_release_gate(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/workgraph/v1/graphs/{graph_id}/release-gate"))

    def get_workgraph_proof(self, graph_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/workgraph/v1/graphs/{graph_id}/proof"))

    def verify_workgraph_proof(self, proof: dict[str, object]) -> dict[str, object]:
        proof_id = str(proof.get("proof_id", "latest")) or "latest"
        return cast("dict[str, object]",
                    self._post(f"/api/workgraph/v1/proofs/{proof_id}/verify", proof))

    def compile_workgraph_playbook(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/workgraph/v1/playbooks"))

    def match_workgraph_playbook(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/workgraph/v1/playbooks"))

    def get_workgraph_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/workgraph/v1/metrics"))


__all__ = ["WorkGraphClient", "WorkGraphSDKError"]
