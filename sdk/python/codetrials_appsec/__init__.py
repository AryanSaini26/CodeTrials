"""CodeTrials AppSec Digital Twin + Validation Lab SDK (Python).

Let external tools drive the validation loop: create a twin, discover the surface, generate
and run validation campaigns, fetch exploit graphs, and fetch/verify validation proofs.

    from codetrials_appsec import AppSecClient

    client = AppSecClient(base_url="http://localhost:8090")
    twin = client.create_twin()
    client.discover(twin["twin_id"])
    campaign = client.create_campaign("idor")
    run = client.run_campaign(campaign["campaign_id"])
    assert client.verify_proof(run["run_id"])["verified"]

Responses carry only categories, hashes, buckets, decisions, and reason codes.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class AppSecSDKError(RuntimeError):
    pass


class AppSecClient:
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

    # --- twin -----------------------------------------------------------------

    def create_twin(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/appsec-twin/v1/twins"))

    def list_twins(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/appsec-twin/v1/twins"))

    def discover(self, twin_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/appsec-twin/v1/twins/{twin_id}/discover"))

    # --- validation -----------------------------------------------------------

    def create_campaign(self, category: str = "idor") -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/validation/v1/campaigns", {"category": category}))

    def list_campaigns(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/validation/v1/campaigns"))

    def run_campaign(self, campaign_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/validation/v1/campaigns/{campaign_id}/run"))

    def get_run(self, run_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/validation/v1/runs/{run_id}"))

    def get_exploit_graph(self, run_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/validation/v1/runs/{run_id}/exploit-graph"))

    def get_proof(self, run_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/validation/v1/runs/{run_id}/proof"))

    def verify_proof(self, run_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/validation/v1/proofs/{run_id}/verify"))

    def get_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/validation/v1/metrics"))


__all__ = ["AppSecClient", "AppSecSDKError"]
