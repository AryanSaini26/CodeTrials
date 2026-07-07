# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 34-36: ADR dashboard routes, API endpoints, and SDK surface."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.adr.api import create_adr_api
from codetrials.adr.store import init_layout, save_latest
from codetrials.dashboard.app import create_dashboard

_PAGES = (
    "/app/adr",
    "/app/adr/telemetry",
    "/app/adr/sessions",
    "/app/adr/detections",
    "/app/adr/incidents",
    "/app/adr/correlation",
    "/app/adr/risk",
    "/app/adr/investigation",
    "/app/adr/response",
    "/app/adr/exports",
    "/app/adr/proofs",
    "/app/adr/reports",
    "/app/adr/metrics",
    "/app/adr/readiness",
)


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "agent-sessions.json", {
        "session_count": 1, "sessions": [{
            "session_id": "ctadrsess_x", "public_safe_summary": "session_risky_001: t",
            "agent_category": "unknown", "risk_domain": "standard",
            "signals": ["secret_to_network_flow"]}]})
    save_latest(tmp_path, "adr-incidents.json", {"incident_count": 1, "incidents": [{
        "incident_id": "ctadrinc_x", "friendly_id": "incident_001",
        "incident_category": "secret_exfiltration_attempt", "severity": "critical"}]})


# --- dashboard --------------------------------------------------------------

def test_all_adr_pages_render(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    for page in _PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        assert "adr" in response.text.lower() or "Detection" in response.text


def test_sessions_page_shows_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert "session_risky_001" in client.get("/app/adr/sessions").text


def test_detections_page_lists(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert "secret_to_network_flow" in client.get("/app/adr/detections").text


def test_pages_no_forbidden_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert "password" not in client.get("/app/adr").text.lower()


# --- API --------------------------------------------------------------------

def test_api_detections_and_metrics(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_adr_api(tmp_path))
    detections = client.get("/api/adr/v1/detections")
    assert detections.status_code == 200
    assert detections.json()["kind"] == "adr_detection_catalog"
    metrics = client.get("/api/adr/v1/metrics")
    assert metrics.json()["mode"] == "local_demo"


def test_api_pipeline(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_adr_api(tmp_path))
    assert client.post("/api/adr/v1/ingest").status_code == 200
    assert client.post("/api/adr/v1/sessions/build").status_code == 200
    detect = client.post("/api/adr/v1/detect", json={"profile": "strict-security"})
    assert detect.status_code == 200
    assert client.post("/api/adr/v1/correlate").status_code == 200


def test_api_incident_404(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_adr_api(tmp_path))
    assert client.get("/api/adr/v1/incidents/nope").status_code == 404
    assert client.get("/api/adr/v1/incidents/incident_001").status_code == 200


def test_api_auth_enforced(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_adr_api(tmp_path, token="secret"))
    assert client.post("/api/adr/v1/ingest").status_code == 401
    ok = client.post("/api/adr/v1/ingest", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


# --- SDK --------------------------------------------------------------------

def test_python_sdk_surface() -> None:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))
    from codetrials_adr import AdrClient

    client = AdrClient(base_url="http://localhost:9")
    for method in (
        "ingest_adr_telemetry", "build_adr_sessions", "list_adr_sessions", "get_adr_session",
        "list_adr_detections", "run_adr_detections", "correlate_adr_detections",
        "list_adr_incidents", "get_adr_incident", "score_adr_risk", "investigate_adr_incident",
        "plan_adr_response", "run_adr_response", "get_adr_proof", "verify_adr_proof",
        "get_adr_metrics",
    ):
        assert callable(getattr(client, method))


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "adr.ts"
    text = ts.read_text(encoding="utf-8")
    assert "class AdrClient" in text
    for method in ("ingestAdrTelemetry", "runAdrDetections", "verifyAdrProof", "getAdrMetrics"):
        assert method in text
    index = ts.parent / "index.ts"
    assert 'export * from "./adr.js";' in index.read_text(encoding="utf-8")
