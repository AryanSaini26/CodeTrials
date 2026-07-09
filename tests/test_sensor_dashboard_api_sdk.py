# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: sensor dashboard routes, API, and SDK."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.sensor.api import create_sensor_api

_SENSOR_PAGES = (
    "/app/sensor", "/app/sensor/schema", "/app/sensor/privacy", "/app/sensor/events",
    "/app/sensor/github", "/app/sensor/mcp", "/app/sensor/ci", "/app/sensor/local-agent",
    "/app/sensor/store", "/app/sensor/exports", "/app/sensor/replay", "/app/sensor/feeds",
    "/app/sensor/proofs", "/app/sensor/reports", "/app/sensor/metrics", "/app/sensor/readiness",
)


def test_dashboard_routes(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))
    for page in _SENSOR_PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        assert "sensor" in response.text.lower()


def test_api_full_pipeline(tmp_path: Path) -> None:
    client = TestClient(create_sensor_api(tmp_path))
    assert client.post("/api/sensor/v1/init").json()["state"] == "sensor_ready"
    assert "schema_version" in client.get("/api/sensor/v1/schema").json()

    gh = client.post("/api/sensor/v1/github/events", json={
        "events": [{"delivery_id": "d1", "event_type": "pull_request", "action": "opened"}]}).json()
    assert gh["event_count"] == 1

    norm = client.post("/api/sensor/v1/normalize", json={
        "sources": {"github": {"events": gh["events"]}}}).json()
    events = norm["events"]
    assert norm["event_count"] == 1

    assert client.post("/api/sensor/v1/store", json={"events": events}).json()["valid"] is True
    assert client.post("/api/sensor/v1/export", json={
        "events": events, "format": "jsonl"}).json()["state"] == "sensor_export_ready"
    assert client.post("/api/sensor/v1/replay", json={"events": events}).json()["replay_status"]
    assert client.post("/api/sensor/v1/feed/gateway", json={
        "events": events}).json()["state"] == "sensor_feed_ready"
    assert client.get("/api/sensor/v1/metrics").json()["mode"] == "local_demo"


def test_api_privacy_rejects_forbidden() -> None:
    client = TestClient(create_sensor_api(Path(".")))
    result = client.post("/api/sensor/v1/privacy/check", json={
        "events": [{"source_system": "mcp", "prompt": "leak"}]}).json()
    assert result["rejected_count"] == 1


def test_api_auth_token() -> None:
    client = TestClient(create_sensor_api(Path("."), token="secret"))
    assert client.post("/api/sensor/v1/init").status_code == 401
    assert client.post(
        "/api/sensor/v1/init", headers={"Authorization": "Bearer secret"}).status_code == 200


def test_python_sdk_methods_exist() -> None:
    import sys

    sdk_dir = Path(__file__).resolve().parents[1] / "sdk" / "python"
    sys.path.insert(0, str(sdk_dir))
    try:
        from codetrials_sensor import SensorClient
    finally:
        sys.path.remove(str(sdk_dir))
    client = SensorClient(base_url="http://localhost:8080")
    for method in (
        "init_sensor", "get_sensor_status", "export_sensor_schema", "validate_sensor_schema",
        "ingest_sensor_github_event", "ingest_sensor_mcp_event", "ingest_sensor_ci_event",
        "ingest_sensor_local_agent_event", "normalize_sensor_telemetry", "check_sensor_privacy",
        "store_sensor_events", "export_sensor_events", "replay_sensor_events", "feed_sensor_target",
        "get_sensor_proof", "verify_sensor_proof", "get_sensor_metrics",
    ):
        assert callable(getattr(client, method)), method


def test_typescript_sdk_present() -> None:
    ts = (Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "sensor.ts")
    text = ts.read_text(encoding="utf-8")
    for method in ("initSensor", "exportSensorSchema", "storeSensorEvents", "verifySensorProof"):
        assert method in text
    index = (Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "index.ts")
    assert "./sensor.js" in index.read_text(encoding="utf-8")
