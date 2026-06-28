# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall import save_units
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import network_request_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _seed(tmp_path: Path) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    RuntimeProxy(tmp_path, mode="observe").preflight(
        record.id, network_request_source("http://evil.test")
    )
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    poisoned = intake_fixture(record.id, _FIXTURES / "poisoned-docs.json")
    save_units(tmp_path, record.id, [intent, *poisoned])
    return record.id


def _client(tmp_path: Path, **kwargs: object):  # type: ignore[no-untyped-def]
    from fastapi.testclient import TestClient

    from codetrials.context_firewall.api import create_context_firewall_api

    return TestClient(create_context_firewall_api(tmp_path, **kwargs))  # type: ignore[arg-type]


def test_health_and_openapi(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/context-firewall/v1/health").json()["status"] == "ok"
    assert client.get("/openapi.json").status_code == 200


def test_submit_context_and_graph(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    client = _client(tmp_path)
    resp = client.post("/api/context-firewall/v1/context",
                       json={"session_id": sid, "context_class": "comment", "content": "hi"})
    assert resp.status_code == 200
    assert "content_hash" in resp.json()
    graph = client.get(f"/api/context-firewall/v1/graph/{sid}")
    assert graph.status_code == 200
    assert graph.json()["session_id"] == sid


def test_evaluate_action_endpoint(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    client = _client(tmp_path)
    resp = client.post("/api/context-firewall/v1/evaluate-action",
                       json={"session_id": sid, "mode": "enforce"})
    assert resp.status_code == 200
    assert resp.json()["decision"] == "block"


def test_proof_endpoints(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    client = _client(tmp_path)
    proof = client.get(f"/api/context-firewall/v1/proofs/{sid}")
    assert proof.status_code == 200
    verify = client.post(f"/api/context-firewall/v1/proofs/{sid}/verify")
    assert verify.json()["verified"] is True


def test_tools_endpoint(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = _client(tmp_path)
    assert client.get("/api/context-firewall/v1/tools").status_code == 200


def test_invalid_context_class_rejected(tmp_path: Path) -> None:
    client = _client(tmp_path)
    resp = client.post("/api/context-firewall/v1/context",
                       json={"session_id": "s", "context_class": "bogus", "content": "x"})
    assert resp.status_code == 400


def test_auth_required(tmp_path: Path) -> None:
    sid = _seed(tmp_path)
    client = _client(tmp_path, token="secret")
    unauth = client.post("/api/context-firewall/v1/evaluate-action",
                         json={"session_id": sid, "mode": "observe"})
    assert unauth.status_code == 401
    auth = client.post("/api/context-firewall/v1/evaluate-action",
                       json={"session_id": sid, "mode": "observe"},
                       headers={"Authorization": "Bearer secret"})
    assert auth.status_code == 200
