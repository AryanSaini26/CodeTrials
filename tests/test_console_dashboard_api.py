# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7-14: console dashboard routes + API."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.console.api import create_console_api
from codetrials.console.demo_state import build_demo_state
from codetrials.console.store import init_layout, save_latest
from codetrials.dashboard.app import create_dashboard

_ROUTES = (
    "/app/console", "/app/console/setup", "/app/console/sessions", "/app/console/incidents",
    "/app/console/trust", "/app/console/evidence", "/app/console/reports",
    "/app/console/readiness",
)


def _seed(root: Path, scenario: str = "risky-agent-session") -> dict[str, object]:
    init_layout(root)
    state = build_demo_state(scenario)
    save_latest(root, "demo-state.json", state)
    return state


def test_all_console_routes_load(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    for route in _ROUTES:
        response = client.get(route)
        assert response.status_code == 200, route
        assert "console" in response.text.lower()


def test_session_and_incident_detail_routes(tmp_path: Path) -> None:
    state = _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    incident_id = state["incidents"][0]["incident_id"]
    assert client.get(f"/app/console/incidents/{incident_id}").status_code == 200
    assert client.get("/app/console/incidents/nope").status_code == 200  # graceful not-found page
    assert client.get("/app/console/sessions/whatever").status_code == 200


def test_routes_do_not_leak_forbidden_data(tmp_path: Path) -> None:
    _seed(tmp_path, "trust-governance-review")
    client = TestClient(create_dashboard(tmp_path))
    for route in _ROUTES:
        text = client.get(route).text.lower()
        for banned in ("password", "secret_value", "-----begin"):
            assert banned not in text


def test_api_endpoints(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_console_api(tmp_path))
    assert client.post("/api/console/v1/state/build").status_code == 200
    assert client.get("/api/console/v1/state").status_code == 200
    assert client.get("/api/console/v1/setup").status_code == 200
    assert "sessions" in client.get("/api/console/v1/sessions").json()
    assert "incidents" in client.get("/api/console/v1/incidents").json()
    assert client.get("/api/console/v1/trust").status_code == 200
    assert client.get("/api/console/v1/evidence").status_code == 200
    assert client.post("/api/console/v1/proofs/verify-linked").status_code == 200
    actions = client.get("/api/console/v1/recommended-actions").json()
    assert "recommended_next_actions" in actions
    validate = client.post("/api/console/v1/state/validate", json={})
    assert validate.status_code == 200


def test_api_detail_and_404(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_console_api(tmp_path))
    client.post("/api/console/v1/state/build")
    assert client.get("/api/console/v1/incidents/ctinc_demo1").status_code in (200, 404)
    assert client.get("/api/console/v1/sessions/missing").status_code == 404


def test_api_auth_token(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_console_api(tmp_path, token="secret"))
    assert client.post("/api/console/v1/state/build").status_code == 401
    assert client.post(
        "/api/console/v1/state/build", headers={"Authorization": "Bearer secret"}
    ).status_code == 200
