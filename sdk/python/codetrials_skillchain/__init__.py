"""CodeTrials Verified Agent Skillchain SDK (Python).

Drive the Skillchain flow against a local/self-hosted Skillchain API: create/list/show packages, run
conformance/scan/compatibility/sandbox, sign/verify, publish to a registry, plan installs, verify
install proofs, list/create advisories, and fetch metrics.

    from codetrials_skillchain import SkillchainClient

    client = SkillchainClient(base_url="http://localhost:8099")
    result = client.check_skillchain_conformance("latest")
    metrics = client.get_skillchain_metrics()

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
operations are local/fixture-based; there are no real network installs.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class SkillchainSDKError(RuntimeError):
    pass


class SkillchainClient:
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

    def create_skillchain_package(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/skillchain/v1/packages", payload))

    def inspect_skillchain_package(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/skillchain/v1/packages/{package_id}"))

    def check_skillchain_conformance(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/conformance"))

    def infer_skillchain_permissions(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/scan"))

    def generate_skill_bom(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/conformance"))

    def scan_skillchain_package(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/scan"))

    def check_skillchain_compatibility(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/compatibility"))

    def validate_skillchain_sandbox(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/sandbox"))

    def sign_skillchain_package(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/sign"))

    def verify_skillchain_package(self, package_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post(f"/api/skillchain/v1/packages/{package_id}/verify"))

    def publish_skillchain_package(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/skillchain/v1/registry/publish"))

    def plan_skillchain_install(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/skillchain/v1/install-plan"))

    def verify_skillchain_install_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/skillchain/v1/install-proof/verify", proof))

    def create_skillchain_advisory(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/skillchain/v1/advisories", payload))

    def get_skillchain_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/skillchain/v1/metrics"))


__all__ = ["SkillchainClient", "SkillchainSDKError"]
