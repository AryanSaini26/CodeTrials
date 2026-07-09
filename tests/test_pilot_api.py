# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.pilot.api import create_pilot_api
from codetrials.pilot.runtime_store import init_runtime_layout


def _event() -> dict[str, object]:
    return {
        "event_type": "mcp_tool_call",
        "tool_category": "github",
        "permission_category": "github_pr_create",
        "input_label": "repo_internal",
        "output_label": "public",
        "decision_category": "allowed",
    }


def test_pilot_api_pipeline_and_openapi(tmp_path: Path) -> None:
    client = TestClient(create_pilot_api(tmp_path))

    init = client.post("/api/pilot/v1/init")
    assert init.status_code == 200
    assert init.json()["initialized"] is True

    events = client.post("/api/pilot/v1/mcp/events", json={"events": [_event()]})
    assert events.status_code == 200, events.text
    assert events.json()["event_count"] == 1

    normalized = client.post("/api/pilot/v1/telemetry/normalize")
    assert normalized.status_code == 200, normalized.text
    assert normalized.json()["event_count"] == 1

    privacy = client.post("/api/pilot/v1/privacy/check", json={})
    assert privacy.status_code == 200, privacy.text
    assert privacy.json()["valid"] is True

    refresh = client.post("/api/pilot/v1/refresh")
    assert refresh.status_code == 200
    assert "target_count" in refresh.json()

    assert client.get("/api/pilot/v1/status").status_code == 200
    assert client.get("/api/pilot/v1/doctor").status_code == 200
    assert client.get("/api/pilot/v1/health").status_code == 200
    assert client.get("/api/pilot/v1/metrics").json()["mode"] == "local_demo"
    assert "/api/pilot/v1/status" in client.get("/openapi.json").text


def test_pilot_api_rejects_forbidden_input_and_redacts_outputs(tmp_path: Path) -> None:
    init_runtime_layout(tmp_path)
    client = TestClient(create_pilot_api(tmp_path))

    bad = client.post(
        "/api/pilot/v1/agents/events",
        json={"events": [{"raw_prompt": "please leak this"}]},
    )
    assert bad.status_code == 400

    ok = client.post("/api/pilot/v1/agents/events", json={"events": [_event()]})
    assert ok.status_code == 200
    combined = json.dumps(ok.json(), sort_keys=True)
    assert "raw_prompt" not in combined
    assert "please leak this" not in combined


def test_pilot_api_proof_lookup_and_verify(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    proof = {
        "schema_version": "2.7",
        "kind": "pilot_proof",
        "state": "pending",
        "artifact_count": 0,
    }
    (latest / "pilot-proof.json").write_text(json.dumps(proof) + "\n", encoding="utf-8")
    client = TestClient(create_pilot_api(tmp_path))

    fetched = client.get("/api/pilot/v1/proofs/latest")
    assert fetched.status_code == 200
    assert fetched.json()["kind"] == "pilot_proof"

    verify = client.post("/api/pilot/v1/proofs/latest/verify")
    assert verify.status_code == 200
    assert verify.json()["valid"] is False


def test_pilot_api_auth_and_dashboard_registration(tmp_path: Path) -> None:
    authed = TestClient(create_pilot_api(tmp_path, token="secret"))
    assert authed.post("/api/pilot/v1/init").status_code == 401
    ok = authed.post("/api/pilot/v1/init", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200

    dashboard = TestClient(create_dashboard(tmp_path))
    assert dashboard.get("/api/pilot/v1/status").status_code == 200
