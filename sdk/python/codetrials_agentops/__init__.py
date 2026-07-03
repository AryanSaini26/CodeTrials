"""CodeTrials AgentOps Control Plane SDK (Python).

Drive the AgentOps loop: mine and classify tasks, register agents, run benchmarks, build the trust
model, route tasks, run shadow decisions, evaluate traces, generate interventions, and fetch/verify
proofs.

    from codetrials_agentops import AgentOpsClient

    client = AgentOpsClient(base_url="http://localhost:8099")
    task = client.classify_agentops_tasks({"task_id": "cttask_x", "signals": {...}})["task"]
    decision = client.route_task(task)["routing_decision"]
    proof = client.get_agentops_proof()
    assert client.verify_agentops_proof(proof)["verified"]

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class AgentOpsSDKError(RuntimeError):
    pass


class AgentOpsClient:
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

    def mine_agentops_tasks(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/tasks/mine", payload))

    def classify_agentops_tasks(self, task: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/tasks/classify", task))

    def register_agent(self, name: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/tasks/classify",
                                                    {"agent": name}))

    def run_agent_benchmark(self, manifest: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/tasks/mine", manifest))

    def build_trust_model(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/agentops/v1/trust"))

    def route_task(self, task: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/route", task))

    def run_shadow_decision(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/route", payload))

    def evaluate_agent_trace(self, features: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/monitor/evaluate",
                                                    {"features": features}))

    def generate_intervention(self, monitor_result: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/intervention",
                                                    monitor_result))

    def get_agentops_proof(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/agentops/v1/proofs/latest"))

    def verify_agentops_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/agentops/v1/proofs/verify", proof))

    def get_agentops_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/agentops/v1/metrics"))


__all__ = ["AgentOpsClient", "AgentOpsSDKError"]
