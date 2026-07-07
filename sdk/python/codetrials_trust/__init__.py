"""CodeTrials Agent Trust Center SDK (Python).

Drive the Trust Center flow against a local/self-hosted CodeTrials Trust API: index evidence, build
the governance inventory, evaluate controls, map frameworks, score trust, analyze gaps, generate and
answer questionnaires, generate the Trust Center and audit package, and fetch/verify the proof.

    from codetrials_trust import TrustClient

    client = TrustClient(base_url="http://localhost:8080")
    client.index_trust_evidence()
    client.build_trust_inventory()
    client.evaluate_trust_controls()
    score = client.get_trust_score()

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
operations are local/fixture-based; there is no network access and no compliance/certification
claim.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class TrustSDKError(RuntimeError):
    pass


class TrustClient:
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

    def index_trust_evidence(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/evidence/index"))

    def verify_trust_evidence_index(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/trust/v1/evidence"))

    def build_trust_inventory(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/inventory/build"))

    def evaluate_trust_controls(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/controls/evaluate"))

    def map_trust_framework(self, framework: str = "iso-42001") -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/trust/v1/frameworks/map", {"framework": framework}))

    def get_trust_score(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/trust/v1/score"))

    def analyze_trust_gaps(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/trust/v1/gaps"))

    def generate_trust_roadmap(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/trust/v1/gaps"))

    def generate_trust_questionnaire(
        self, profile: str = "customer-security-review"
    ) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/trust/v1/questionnaire", {"profile": profile}))

    def answer_trust_questionnaire(
        self, profile: str = "customer-security-review"
    ) -> dict[str, object]:
        return cast("dict[str, object]",
                    self._post("/api/trust/v1/questionnaire", {"profile": profile}))

    def generate_trust_center(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/center"))

    def generate_trust_audit_package(self) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/center"))

    def get_trust_proof(self, proof_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(f"/api/trust/v1/proofs/{proof_id}"))

    def verify_trust_proof(self, proof: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/trust/v1/proofs/latest/verify", proof))

    def get_trust_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/trust/v1/metrics"))


__all__ = ["TrustClient", "TrustSDKError"]
