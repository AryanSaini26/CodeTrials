"""CodeTrials Enterprise Agent Security Gateway SDK (Python).

Drive the enterprise flow against a local/self-hosted CodeTrials Enterprise API: init, status,
integrations, build/fetch inventory, evaluate policy and events, fetch the audit log, verify a
proof, and read deployment health.

    from codetrials_enterprise import EnterpriseClient

    client = EnterpriseClient(base_url="http://localhost:8080")
    client.init_enterprise()
    inventory = client.build_enterprise_inventory()
    result = client.evaluate_enterprise_events(
        {"mcp_inventory": {"tools": [...]}, "profile": "github-mcp-ci"})

Responses carry only categories, buckets, labels, decisions, reason codes, hashes, and signatures.
All operations are local/fixture-based; there are no real credentials and no real network access.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class EnterpriseSDKError(RuntimeError):
    pass


class EnterpriseClient:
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

    def init_enterprise(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/enterprise/v1/init"))

    def get_enterprise_status(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/enterprise/v1/status"))

    def build_enterprise_inventory(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/enterprise/v1/inventory/build"))

    def get_enterprise_inventory(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/enterprise/v1/inventory"))

    def evaluate_enterprise_events(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/enterprise/v1/evaluate-events", payload))

    def build_enterprise_audit_log(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/enterprise/v1/audit-log"))

    def get_enterprise_report(self) -> dict[str, object]:
        # The report is served as data via the inventory + evaluation endpoints; the SDK returns
        # the inventory projection used to render a report client-side.
        return cast("dict[str, object]", self._get("/api/enterprise/v1/inventory"))

    def verify_enterprise_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/enterprise/v1/proof/verify", proof))

    def get_enterprise_health(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/enterprise/v1/health"))


__all__ = ["EnterpriseClient", "EnterpriseSDKError"]
