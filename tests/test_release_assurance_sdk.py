# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AI Release Assurance SDKs (Phase 27)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.release_assurance.api import create_release_assurance_api

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_release import ReleaseClient  # noqa: E402

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"
_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


class _Backed(ReleaseClient):
    def __init__(self, client: TestClient) -> None:
        super().__init__(base_url="http://testserver")
        self._client = client

    def _get(self, path: str) -> object:  # type: ignore[override]
        return self._client.get(path).json()

    def _post(self, path: str, payload: dict[str, object] | None = None) -> object:  # type: ignore[override]
        return self._client.post(path, json=payload or {}).json()


def _sdk(tmp_path: Path) -> _Backed:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return _Backed(TestClient(create_release_assurance_api(tmp_path)))


def test_full_sdk_flow(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    payload = json.loads(_FIX.read_text(encoding="utf-8"))
    collected = client.collect_release_evidence(payload)
    cid = str(collected["candidate"]["release_candidate_id"])
    assert client.get_release_risk_profile(cid)["overall_risk"]
    assert client.generate_release_plan(cid)["strategy"]
    assert client.evaluate_release_gate(cid)["decision"]
    attestation = client.generate_release_attestation(cid)
    assert attestation["verified"] is True
    verify = client.verify_release_attestation(str(attestation["attestation_id"]))
    assert verify["verified"] is True


def test_telemetry_and_metrics(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    client.collect_release_evidence(json.loads(_FIX.read_text(encoding="utf-8")))
    telemetry = json.loads((_TEL / "payment-regression.json").read_text(encoding="utf-8"))
    client.replay_release_telemetry(telemetry)
    assert client.get_release_outcome()["decision"] == "release_outcome_unsafe"
    assert "release_candidates_evaluated" in client.get_release_metrics()


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "release.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    for method in ("collectReleaseEvidence", "getReleaseRiskProfile", "generateReleasePlan",
                   "evaluateReleaseGate", "generateReleaseAttestation",
                   "verifyReleaseAttestation", "getReleaseOutcome", "getReleaseMetrics"):
        assert method in text
    index = ts.parent / "index.ts"
    assert "./release.js" in index.read_text(encoding="utf-8")
