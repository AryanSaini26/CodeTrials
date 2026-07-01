# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from tests.git_helpers import create_repository

INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_dashboard(create_repository(tmp_path / "repo")))


def _incident_payload() -> dict[str, object]:
    return json.loads(
        (INCIDENTS / "payment-error-spike-after-ai-release.json").read_text(encoding="utf-8")
    )


def _release_payload() -> dict[str, object]:
    return json.loads(
        (RELEASES / "incident-matching-release.json").read_text(encoding="utf-8")
    )


def _ingest(client: TestClient) -> str:
    response = client.post("/api/incidents/v1/ingest", json=_incident_payload())
    assert response.status_code == 200
    return str(response.json()["incident"]["incident_id"])


def test_incident_api_lifecycle_and_redaction(tmp_path: Path) -> None:
    client = _client(tmp_path)
    incident_id = _ingest(client)

    assert client.get("/api/incidents/v1/incidents").json()["incidents"]
    shown = client.get(f"/api/incidents/v1/incidents/{incident_id}")
    assert shown.status_code == 200
    assert "raw_private_ref" not in shown.text
    assert "fixture://incidents" not in shown.text

    link = client.post(
        f"/api/incidents/v1/incidents/{incident_id}/link-release",
        json={"release": _release_payload()},
    )
    assert link.status_code == 200
    assert link.json()["linked_release_id"] == "ctrel_payment_ai_001"

    timeline = client.post(f"/api/incidents/v1/incidents/{incident_id}/timeline", json={})
    graph = client.post(f"/api/incidents/v1/incidents/{incident_id}/causal-graph", json={})
    attribution = client.post(f"/api/incidents/v1/incidents/{incident_id}/attribution", json={})
    recovery = client.post(f"/api/incidents/v1/incidents/{incident_id}/recovery-plan", json={})
    postmortem = client.post(f"/api/incidents/v1/incidents/{incident_id}/postmortem", json={})
    proof = client.get(f"/api/incidents/v1/incidents/{incident_id}/proof")
    metrics = client.get("/api/incidents/v1/metrics")

    for response in (timeline, graph, attribution, recovery, postmortem, proof, metrics):
        assert response.status_code == 200
        for forbidden in ("fixture://", "raw logs", "stack trace", "customer email"):
            assert forbidden not in response.text

    proof_id = proof.json()["proof"]["proof_id"]
    verified = client.post(f"/api/incidents/v1/proofs/{proof_id}/verify", json={})
    assert verified.status_code == 200
    assert verified.json()["verified"] is True


def test_incident_api_validates_inputs_and_generates_openapi(tmp_path: Path) -> None:
    client = _client(tmp_path)

    invalid = client.post("/api/incidents/v1/ingest", json={"incident_id": "ctinc_bad"})
    assert invalid.status_code == 422

    spec = client.get("/openapi.json").json()
    assert "/api/incidents/v1/ingest" in spec["paths"]
    assert "/api/incidents/v1/incidents/{incident_id}/proof" in spec["paths"]


def test_incident_api_uses_existing_bearer_auth_convention(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CODETRIALS_INCIDENT_API_TOKEN", "secret")
    client = _client(tmp_path)

    unauth = client.post("/api/incidents/v1/ingest", json=_incident_payload())
    assert unauth.status_code == 401

    ok = client.post(
        "/api/incidents/v1/ingest",
        json=_incident_payload(),
        headers={"Authorization": "Bearer secret"},
    )
    assert ok.status_code == 200
