"""CodeTrials Continuous Agent Red Team SDK (Python).

Drive the red-team validation flow against a local/self-hosted CodeTrials Red Team API: build the
attack surface, list the catalog, generate a suite, run it, evaluate and score it, get the
remediation plan, and fetch/verify the proof.

    from codetrials_redteam import RedteamClient

    client = RedteamClient(base_url="http://localhost:8080")
    client.build_redteam_surface({"assets": {"tools": 5}})
    suite = client.generate_redteam_suite("github-mcp-ci")
    run = client.run_redteam_suite(suite)
    evaluation = client.evaluate_redteam_run()

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
operations are local/fixture-based; there are no real attacks and no real network access.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class RedteamSDKError(RuntimeError):
    pass


class RedteamClient:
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

    def build_redteam_surface(self, inventory: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/redteam/v1/surface/build", {"inventory": inventory}))

    def list_redteam_catalog(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/redteam/v1/catalog"))

    def generate_redteam_suite(self, profile: str = "github-mcp-ci") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/redteam/v1/suites", {"profile": profile}))

    def run_redteam_suite(self, suite: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/redteam/v1/runs", {"suite": suite}))

    def evaluate_redteam_run(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/redteam/v1/evaluate"))

    def score_redteam_run(self, run_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/redteam/v1/scores/{run_id}"))

    def get_redteam_remediation_plan(self, run_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/redteam/v1/remediations/{run_id}"))

    def get_redteam_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/redteam/v1/proofs/{proof_id}"))

    def verify_redteam_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/redteam/v1/proofs/latest/verify", proof))

    def get_redteam_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/redteam/v1/metrics"))


__all__ = ["RedteamClient", "RedteamSDKError"]
