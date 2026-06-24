# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials_cloud import create_cloud_app

_PUBLIC_PAYLOAD = {
    "visibility": "public",
    "suite_run_id": "suite-1",
    "summary": {
        "suite_name": "Demo",
        "agents": [
            {"rank": 1, "agent_name": "claude", "pass_rate": 0.9, "verdict": "trusted"}
        ],
    },
    "findings_metadata": {"total": 0, "by_category": {}, "by_severity": {}},
}


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_cloud_app(tmp_path / "cloud.db"))


def test_health(tmp_path: Path) -> None:
    response = _client(tmp_path).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_public_upload_and_view(tmp_path: Path) -> None:
    client = _client(tmp_path)
    upload = client.post("/api/v1/uploads", json=_PUBLIC_PAYLOAD)
    assert upload.status_code == 200
    body = upload.json()
    assert body["visibility"] == "public"
    slug = body["public_slug"]

    report = client.get(f"/api/v1/reports/{body['id']}")
    assert report.status_code == 200

    public_page = client.get(f"/api/v1/public/reports/{slug}")
    assert public_page.status_code == 200
    assert "claude" in public_page.text


def test_private_upload_requires_token(tmp_path: Path) -> None:
    client = _client(tmp_path)
    payload = {**_PUBLIC_PAYLOAD, "visibility": "private"}
    denied = client.post("/api/v1/uploads", json=payload)
    assert denied.status_code == 401

    token = client.post("/api/v1/tokens").json()["token"]
    allowed = client.post(
        "/api/v1/uploads", json=payload, headers={"Authorization": f"Bearer {token}"}
    )
    assert allowed.status_code == 200
    assert allowed.json()["visibility"] == "private"


def test_invalid_token_rejected(tmp_path: Path) -> None:
    client = _client(tmp_path)
    payload = {**_PUBLIC_PAYLOAD, "visibility": "private"}
    response = client.post(
        "/api/v1/uploads", json=payload, headers={"Authorization": "Bearer bogus"}
    )
    assert response.status_code == 401


def test_summary_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path)
    report_id = client.post("/api/v1/uploads", json=_PUBLIC_PAYLOAD).json()["id"]
    summary = client.get(f"/api/v1/reports/{report_id}/summary")
    assert summary.status_code == 200
    assert summary.json()["suite_name"] == "Demo"


def test_missing_report_404(tmp_path: Path) -> None:
    assert _client(tmp_path).get("/api/v1/reports/nope").status_code == 404


def test_lead_capture(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.post(
        "/api/v1/leads",
        json={"name": "Dana", "email": "dana@acme.test", "company": "Acme", "team_size": "20"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "received"


def test_lead_requires_email(tmp_path: Path) -> None:
    response = _client(tmp_path).post("/api/v1/leads", json={"name": "No Email"})
    assert response.status_code == 422
