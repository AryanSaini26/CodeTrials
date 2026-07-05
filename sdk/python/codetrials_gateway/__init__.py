"""CodeTrials Agent Access Gateway SDK (Python).

Drive the Gateway flow against a local/self-hosted Gateway API: register agents/tools, attest, infer
permissions, evaluate policy/calls, create context, plan/issue/revoke fixture credentials, analyze
data-flow, create approvals, quarantine/kill, and fetch/verify gateway proofs and metrics.

    from codetrials_gateway import GatewayClient

    client = GatewayClient(base_url="http://localhost:8099")
    decision = client.evaluate_gateway_call({"agent": "claude-code", "tool_category": "network",
                                             "permission_category": "network_access",
                                             "input_label": "secret_like"})
    metrics = client.get_gateway_metrics()

Responses carry only categories, buckets, labels, decisions, reason codes, hashes, and signatures.
All operations are local/fixture-based; there are no real credentials and no real network access.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class GatewaySDKError(RuntimeError):
    pass


class GatewayClient:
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

    def register_gateway_agent(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/agents", payload))

    def register_gateway_tool(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/tools", payload))

    def attest_gateway_tool(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/attest", payload))

    def infer_gateway_permissions(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/gateway/v1/permissions/infer", payload))

    def evaluate_gateway_policy(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/policy/evaluate", payload))

    def create_gateway_context(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/context", payload))

    def plan_gateway_credentials(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/credentials/plan", payload))

    def issue_gateway_credentials(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/credentials/issue", payload))

    def revoke_gateway_credentials(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/gateway/v1/credentials/revoke", payload))

    def evaluate_gateway_call(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/calls/evaluate", payload))

    def analyze_gateway_dataflow(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/dataflow/analyze", payload))

    def create_gateway_approval(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/approvals", payload))

    def quarantine_gateway_tool(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/quarantine", payload))

    def kill_gateway_session(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/gateway/v1/kill", payload))

    def get_gateway_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/gateway/v1/proofs/{proof_id}"))

    def verify_gateway_proof(self, proof: dict[str, object]) -> dict[str, object]:
        proof_id = str(proof.get("proof_id", "latest")) or "latest"
        return cast("dict[str, object]",
                    self._post(f"/api/gateway/v1/proofs/{proof_id}/verify", proof))

    def get_gateway_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/gateway/v1/metrics"))


__all__ = ["GatewayClient", "GatewaySDKError"]
