# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials_cloud import create_cloud_app

_REPORT = {
    "visibility": "private",
    "suite_run_id": "s1",
    "summary": {"suite_name": "Demo", "agents": []},
}


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_cloud_app(tmp_path / "cloud.db"))


def _org(client: TestClient, name: str) -> tuple[str, str]:
    body = client.post("/api/v1/orgs", json={"name": name}).json()
    return body["id"], body["token"]


def test_create_org_returns_token(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.post("/api/v1/orgs", json={"name": "Acme Inc"})
    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "acme-inc"
    assert body["token"].startswith("ct_")


def test_me_reflects_token_org(tmp_path: Path) -> None:
    client = _client(tmp_path)
    org_id, token = _org(client, "Acme")
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["org_id"] == org_id


def test_project_scoped_to_org(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _, token = _org(client, "Acme")
    created = client.post(
        "/api/v1/projects", json={"name": "app"}, headers={"Authorization": f"Bearer {token}"}
    )
    assert created.status_code == 200
    listed = client.get("/api/v1/projects", headers={"Authorization": f"Bearer {token}"}).json()
    assert len(listed["projects"]) == 1
    assert listed["projects"][0]["name"] == "app"


def test_projects_require_token(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/v1/projects").status_code == 401


def test_reports_do_not_leak_across_orgs(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _, token_a = _org(client, "Acme")
    _, token_b = _org(client, "Beta")
    client.post(
        "/api/v1/reports", json=_REPORT, headers={"Authorization": f"Bearer {token_a}"}
    )
    a_reports = client.get(
        "/api/v1/reports", headers={"Authorization": f"Bearer {token_a}"}
    ).json()
    b_reports = client.get(
        "/api/v1/reports", headers={"Authorization": f"Bearer {token_b}"}
    ).json()
    assert len(a_reports["reports"]) == 1
    assert len(b_reports["reports"]) == 0


def test_report_create_requires_org_token(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/api/v1/reports", json=_REPORT).status_code == 401


def test_unique_slugs(tmp_path: Path) -> None:
    client = _client(tmp_path)
    first = client.post("/api/v1/orgs", json={"name": "Acme"}).json()
    second = client.post("/api/v1/orgs", json={"name": "Acme"}).json()
    assert first["slug"] != second["slug"]
