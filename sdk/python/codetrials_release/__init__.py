"""CodeTrials AI Release Assurance Control Plane SDK (Python).

Drive the release assurance loop: collect pre-merge evidence, build a candidate, profile risk,
generate a plan, evaluate the gate, attest, replay telemetry, and fetch the outcome.

    from codetrials_release import ReleaseClient

    client = ReleaseClient(base_url="http://localhost:8092")
    result = client.collect_release_evidence(payload)
    cid = result["candidate"]["release_candidate_id"]
    client.get_release_risk_profile(cid)
    client.generate_release_plan(cid)
    gate = client.evaluate_release_gate(cid)
    attestation = client.generate_release_attestation(cid)
    assert client.verify_release_attestation(attestation["attestation_id"])["verified"]

Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class ReleaseSDKError(RuntimeError):
    pass


class ReleaseClient:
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

    def collect_release_evidence(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/release-assurance/v1/collect", payload))

    def create_release_candidate(self, payload: dict[str, object]) -> dict[str, object]:
        return self.collect_release_evidence(payload)

    def list_release_candidates(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get(
            "/api/release-assurance/v1/candidates"))

    def get_release_risk_profile(self, candidate_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/release-assurance/v1/candidates/{candidate_id}/risk-profile"))

    def generate_release_plan(self, candidate_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/release-assurance/v1/candidates/{candidate_id}/plan"))

    def evaluate_release_gate(self, candidate_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/release-assurance/v1/candidates/{candidate_id}/gate"))

    def generate_monitor_pack(self, candidate_id: str) -> dict[str, object]:
        # Monitor packs are generated locally; expose the plan's monitors as the contract.
        return self.generate_release_plan(candidate_id)

    def generate_release_attestation(self, candidate_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/release-assurance/v1/candidates/{candidate_id}/attest"))

    def verify_release_attestation(self, attestation_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/release-assurance/v1/attestations/{attestation_id}/verify"))

    def replay_release_telemetry(self, payload: dict[str, object]) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/release-assurance/v1/telemetry/replay", payload))

    def get_release_outcome(self, candidate_id: str = "latest") -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/release-assurance/v1/outcomes/{candidate_id}"))

    def get_release_metrics(self) -> dict[str, object]:
        return cast("dict[str, object]", self._get("/api/release-assurance/v1/metrics"))


__all__ = ["ReleaseClient", "ReleaseSDKError"]
