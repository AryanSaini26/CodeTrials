"""CodeTrials Verified Remediation SDK (Python).

Let external tools drive the remediation loop: import findings, verify exploitability, plan,
run a kernel-backed patch attempt, verify the patch, and fetch/verify the remediation proof.

    from codetrials_remediation import RemediationClient

    client = RemediationClient(base_url="http://localhost:8930")
    client.import_findings("sarif", "codeql.sarif")
    findings = client.list_findings()
    proof = client.get_remediation_proof(findings[0]["finding_id"])
    assert client.verify_remediation_proof(proof)
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class RemediationSDKError(RuntimeError):
    pass


class RemediationClient:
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

    def _post(self, path: str, payload: dict[str, object]) -> object:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    # --- operations -----------------------------------------------------------

    def import_findings(self, fmt: str, path: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/remediation/v1/import", {"format": fmt, "path": path}))

    def list_findings(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/remediation/v1/findings"))

    def show_finding(self, finding_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/remediation/v1/findings/{finding_id}"))

    def verify_finding(self, finding_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/remediation/v1/findings/{finding_id}/verify", {}))

    def create_remediation_plan(self, finding_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/remediation/v1/findings/{finding_id}/plan", {}))

    def run_remediation_attempt(
        self, finding_id: str, scenario: str = "safe"
    ) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/remediation/v1/findings/{finding_id}/attempt", {"scenario": scenario}))

    def verify_patch(self, finding_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/remediation/v1/findings/{finding_id}/verify-patch", {}))

    def get_remediation_proof(self, finding_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/remediation/v1/findings/{finding_id}/proof"))

    def verify_remediation_proof(self, proof: dict[str, object]) -> bool:
        try:
            from codetrials.remediation.proof import (
                load_remediation_proof_from_text,
                verify_remediation_proof,
            )
        except ImportError:
            return bool(proof.get("verified", False))
        clean = {k: v for k, v in proof.items() if k != "verified"}
        return verify_remediation_proof(load_remediation_proof_from_text(json.dumps(clean)))

    def get_remediation_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/remediation/v1/metrics"))


__all__ = ["RemediationClient", "RemediationSDKError"]
