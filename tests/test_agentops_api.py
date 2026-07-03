# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps API (Phase 21)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.agentops.api import create_agentops_api
from codetrials.agentops.proof import build_agentops_proof
from codetrials.agentops.store import init_layout, save_latest

_ROUTING = {"decision": "route_to_agent", "reason_codes": ["AGENT_HIGH_TRUST_FOR_TASK"]}
_MONITOR = {"decision": "monitor_pause", "confidence": "medium",
            "reason_codes": ["EARLY_WARNING_CI_TOUCH"]}


def test_health_and_classify(tmp_path: Path) -> None:
    client = TestClient(create_agentops_api(tmp_path))
    assert client.get("/api/agentops/v1/health").json()["status"] == "ok"
    resp = client.post("/api/agentops/v1/tasks/classify", json={
        "task_id": "cttask_x", "signals": {"touches_auth": True, "total_files": 1}})
    assert resp.status_code == 200
    assert resp.json()["task"]["task_category"] == "auth_change"


def test_monitor_and_intervention(tmp_path: Path) -> None:
    client = TestClient(create_agentops_api(tmp_path))
    resp = client.post("/api/agentops/v1/monitor/evaluate", json={
        "features": {"session_id": "s", "secret_access_signal": True, "features_hash": "h"},
        "mode": "enforce"})
    assert resp.json()["monitor_result"]["decision"] == "monitor_block"
    iv = client.post("/api/agentops/v1/intervention", json=_MONITOR)
    assert iv.json()["intervention"]["action"] == "pause"


def test_proof_endpoints(tmp_path: Path) -> None:
    init_layout(tmp_path)
    proof = build_agentops_proof(routing_decision=_ROUTING, monitor_result=_MONITOR)
    save_latest(tmp_path, "agentops-proof.json", proof.to_dict())
    client = TestClient(create_agentops_api(tmp_path))
    fetched = client.get("/api/agentops/v1/proofs/latest").json()
    assert fetched["proof_id"] == proof.proof_id
    verified = client.post("/api/agentops/v1/proofs/verify", json=fetched).json()
    assert verified["verified"] is True


def test_metrics_and_openapi(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_agentops_api(tmp_path))
    assert "tasks_mined" in client.get("/api/agentops/v1/metrics").json()
    assert client.get("/openapi.json").status_code == 200


def test_auth_enforced(tmp_path: Path) -> None:
    client = TestClient(create_agentops_api(tmp_path, token="secret"))
    assert client.get("/api/agentops/v1/metrics").status_code == 401
    ok = client.get("/api/agentops/v1/metrics", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_responses_public_safe(tmp_path: Path) -> None:
    client = TestClient(create_agentops_api(tmp_path))
    resp = client.post("/api/agentops/v1/tasks/classify", json={
        "task_id": "cttask_x", "signals": {"touches_payment": True, "total_files": 1}})
    blob = resp.text
    for forbidden in ("/Users/", "prompt", "diff --git"):
        assert forbidden not in blob
