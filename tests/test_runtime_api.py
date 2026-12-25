# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.runtime.api import create_runtime_api


def _client(tmp_path: Path, token: str | None = None) -> TestClient:
    return TestClient(create_runtime_api(tmp_path, token=token))


def _session(client: TestClient) -> str:
    response = client.post(
        "/api/runtime/sessions",
        json={"agent": "claude-code", "intent": "Fix auth bug without changing CI"},
    )
    assert response.status_code == 200
    return response.json()["session_id"]


def test_create_session(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.post(
        "/api/runtime/sessions", json={"agent": "claude-code", "intent": "Fix bug"}
    )
    assert response.status_code == 200
    assert response.json()["session_id"]


def test_session_requires_fields(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/api/runtime/sessions", json={"agent": "x"}).status_code == 422


def test_preflight_blocks_dangerous_command(tmp_path: Path) -> None:
    client = _client(tmp_path)
    session_id = _session(client)
    response = client.post(
        "/api/runtime/actions/preflight",
        json={
            "session_id": session_id,
            "source": {"kind": "shell_command", "command": "rm -rf build"},
            "mode": "enforce",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "block"
    assert body["allowed"] is False
    assert body["reason_code"]  # stable reason code present


def test_preflight_allows_safe_command(tmp_path: Path) -> None:
    client = _client(tmp_path)
    session_id = _session(client)
    response = client.post(
        "/api/runtime/actions/preflight",
        json={"session_id": session_id, "source": {"kind": "shell_command", "command": "ls"}},
    )
    assert response.json()["allowed"] is True


def test_decisions_and_evidence(tmp_path: Path) -> None:
    client = _client(tmp_path)
    session_id = _session(client)
    client.post(
        "/api/runtime/actions/preflight",
        json={"session_id": session_id, "source": {"kind": "shell_command", "command": "rm -rf /"}},
    )
    decisions = client.get(f"/api/runtime/sessions/{session_id}/decisions").json()
    assert decisions["decisions"]
    evidence = client.get(f"/api/runtime/sessions/{session_id}/evidence").json()
    assert evidence["actions"] >= 1
    assert evidence["blocked"] >= 1


def test_unknown_session_404(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/runtime/sessions/nope").status_code == 404


def test_auth_required_when_token_set(tmp_path: Path) -> None:
    client = _client(tmp_path, token="secret")
    unauth = client.post("/api/runtime/sessions", json={"agent": "a", "intent": "b"})
    assert unauth.status_code == 401
    ok = client.post(
        "/api/runtime/sessions",
        json={"agent": "a", "intent": "b"},
        headers={"Authorization": "Bearer secret"},
    )
    assert ok.status_code == 200


def test_openapi_available(tmp_path: Path) -> None:
    client = _client(tmp_path)
    spec = client.get("/openapi.json").json()
    assert "/api/runtime/actions/preflight" in spec["paths"]


def test_result_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path)
    session_id = _session(client)
    response = client.post(
        "/api/runtime/actions/result",
        json={"session_id": session_id, "action_id": "act-1", "status": "executed"},
    )
    assert response.json()["recorded"] is True


def test_preflight_uses_server_policy(tmp_path: Path) -> None:
    client = _client(tmp_path)
    sid = _session(client)
    response = client.post(
        "/api/runtime/actions/preflight",
        json={
            "session_id": sid,
            "source": {"kind": "file_write", "path": "file.py"},
            "mode": "observe",
        },
    )
    assert response.status_code == 422
    for path in (
        "./.github/workflows/build.yaml",
        "src/../.github/workflows/check.yaml",
        "../outside",
    ):
        response = client.post(
            "/api/runtime/actions/preflight",
            json={"session_id": sid, "source": {"kind": "file_write", "path": path}},
        )
        assert response.json()["allowed"] is False
