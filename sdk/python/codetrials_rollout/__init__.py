"""CodeTrials AgentOps Rollout Intelligence SDK (Python).

Drive the org-level rollout loop: collect evidence, fetch census/adoption/retention/cost/value/risk
/policy-compliance/governance-gaps/recommendations, simulate rollout changes, and fetch/verify the
rollout proof.

    from codetrials_rollout import RolloutClient

    client = RolloutClient(base_url="http://localhost:8099")
    client.collect_rollout_evidence({"pr_history": {...}})
    census = client.build_agent_census()
    sim = client.simulate_rollout({"action": "expand_agent", "agent": "claude-code"})
    proof = client.get_rollout_proof()
    assert client.verify_rollout_proof(proof)["verified"]

Responses carry only buckets, categories, decisions, reason codes, hashes, and signatures.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class RolloutSDKError(RuntimeError):
    pass


class RolloutClient:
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

    def collect_rollout_evidence(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/rollout/v1/collect", payload))

    def build_agent_census(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/census"))

    def get_rollout_adoption(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/adoption"))

    def get_rollout_retention(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/retention"))

    def get_rollout_cost(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/cost"))

    def get_rollout_value(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/value"))

    def get_rollout_risk(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/risk"))

    def get_policy_compliance(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/policy-compliance"))

    def get_governance_gaps(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/governance-gaps"))

    def simulate_rollout(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/rollout/v1/simulate", payload))

    def get_rollout_recommendations(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/rollout/v1/recommendations"))

    def get_delegation_matrix(self) -> dict[str, object]:
        # Delegation matrix is served via the recommendations bundle locally; fetch stored artifact.
        return cast("dict[str, object]", self._get("/api/rollout/v1/recommendations"))

    def get_rollout_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/rollout/v1/proofs/{proof_id}"))

    def verify_rollout_proof(self, proof: dict[str, object]) -> dict[str, object]:
        proof_id = str(proof.get("proof_id", "latest")) or "latest"
        return cast("dict[str, object]",
                    self._post(f"/api/rollout/v1/proofs/{proof_id}/verify", proof))


__all__ = ["RolloutClient", "RolloutSDKError"]
