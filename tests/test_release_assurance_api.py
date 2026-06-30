# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Tests for the AI Release Assurance API (Phase 26)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.release_assurance.api import create_release_assurance_api

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "ai-pr-payment-change.json"
_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


def _payload() -> dict[str, object]:
    return json.loads(_FIX.read_text(encoding="utf-8"))


def test_health_and_collect(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_release_assurance_api(tmp_path))
    assert client.get("/api/release-assurance/v1/health").json()["status"] == "ok"
    collect = client.post("/api/release-assurance/v1/collect", json=_payload())
    assert collect.status_code == 200
    assert collect.json()["candidate"]["change_type"] == "ai_generated"


def test_full_flow(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_release_assurance_api(tmp_path))
    cid = client.post("/api/release-assurance/v1/collect",
                      json=_payload()).json()["candidate"]["release_candidate_id"]
    risk = client.post(f"/api/release-assurance/v1/candidates/{cid}/risk-profile")
    assert risk.status_code == 200
    assert client.post(f"/api/release-assurance/v1/candidates/{cid}/plan").status_code == 200
    gate = client.post(f"/api/release-assurance/v1/candidates/{cid}/gate")
    assert gate.status_code == 200
    attest = client.post(f"/api/release-assurance/v1/candidates/{cid}/attest")
    assert attest.status_code == 200
    assert attest.json()["verified"] is True
    aid = attest.json()["attestation_id"]
    verify = client.post(f"/api/release-assurance/v1/attestations/{aid}/verify")
    assert verify.json()["verified"] is True


def test_telemetry_and_outcome(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_release_assurance_api(tmp_path))
    client.post("/api/release-assurance/v1/collect", json=_payload())
    telemetry = json.loads((_TEL / "payment-regression.json").read_text(encoding="utf-8"))
    replay = client.post("/api/release-assurance/v1/telemetry/replay", json=telemetry)
    assert replay.status_code == 200
    outcome = client.get("/api/release-assurance/v1/outcomes/latest")
    assert outcome.json()["decision"] == "release_outcome_unsafe"


def test_auth_enforced(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_release_assurance_api(tmp_path, token="secret"))
    assert client.post("/api/release-assurance/v1/collect", json=_payload()).status_code == 401
    ok = client.post("/api/release-assurance/v1/collect", json=_payload(),
                     headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_no_forbidden_data(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_release_assurance_api(tmp_path))
    body = client.post("/api/release-assurance/v1/collect", json=_payload()).text
    for forbidden in ("pr_body", "/users/", "title"):
        assert forbidden not in body
