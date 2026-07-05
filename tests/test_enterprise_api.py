# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 21: enterprise HTTP API."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.enterprise.common import find_forbidden_keys


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_dashboard(tmp_path))


def test_health_and_status(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/enterprise/v1/health").status_code == 200
    assert client.get("/api/enterprise/v1/status").status_code == 200


def test_init_then_inventory(tmp_path: Path) -> None:
    client = _client(tmp_path)
    init = client.post("/api/enterprise/v1/init")
    assert init.status_code == 200
    assert init.json()["initialized"] is True
    build = client.post("/api/enterprise/v1/inventory/build")
    assert build.status_code == 200
    inv = client.get("/api/enterprise/v1/inventory")
    assert inv.status_code == 200
    assert find_forbidden_keys(inv.json()) == []


def test_integrations_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/api/enterprise/v1/integrations")
    assert response.status_code == 200
    assert "github_app" in response.json()["integration_categories"]


def test_policy_evaluate(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.post("/api/enterprise/v1/policy/evaluate",
                           json={"profile": "strict-security"})
    assert response.status_code == 200
    assert response.json()["valid"] is True
    bad = client.post("/api/enterprise/v1/policy/evaluate", json={"profile": "nope"})
    assert bad.status_code == 400


def test_evaluate_events_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path)
    mcp = {"tools": [{"tool_category": "network", "signature_status": "missing",
                      "auth_mode": "token", "flags": ["unsigned"]}]}
    response = client.post("/api/enterprise/v1/evaluate-events",
                           json={"mcp_inventory": mcp, "profile": "github-mcp-ci"})
    assert response.status_code == 200
    assert response.json()["worst_decision"] in {
        "gateway_dataflow_blocked", "gateway_signature_invalid"}
    assert find_forbidden_keys(response.json()) == []


def test_proof_verify_endpoint(tmp_path: Path) -> None:
    from codetrials.enterprise.proof import build_proof

    client = _client(tmp_path)
    proof = build_proof({"evaluation.json": {"worst_decision": "gateway_allow",
                                             "reason_codes": []}})
    response = client.post("/api/enterprise/v1/proof/verify", json=proof.to_dict())
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_audit_log_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/api/enterprise/v1/audit-log")
    assert response.status_code == 200
    assert "event_count" in response.json()


def test_openapi_includes_enterprise(tmp_path: Path) -> None:
    client = _client(tmp_path)
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    assert "/api/enterprise/v1/health" in paths
    assert "/api/enterprise/v1/evaluate-events" in paths
