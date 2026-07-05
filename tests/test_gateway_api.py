# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 27: Gateway API."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.gateway.api import create_gateway_api
from tests.gateway_fixtures import GITHUB_TOOL, SECRET_CALL


def test_api_endpoints(tmp_path: Path) -> None:
    client = TestClient(create_gateway_api(tmp_path))
    assert client.get("/api/gateway/v1/health").status_code == 200
    agent = client.post("/api/gateway/v1/agents", json={"name": "claude-code"})
    assert agent.json()["agent"]["status"] == "agent_verified"
    tool = client.post("/api/gateway/v1/tools", json=GITHUB_TOOL)
    assert tool.json()["tool"]["tool_category"] == "github"
    decision = client.post("/api/gateway/v1/calls/evaluate", json=SECRET_CALL)
    assert str(decision.json()["decision"]["decision"]).startswith("gateway_")
    assert client.get("/api/gateway/v1/metrics").status_code == 200


def test_api_auth(tmp_path: Path) -> None:
    client = TestClient(create_gateway_api(tmp_path, token="secret"))
    assert client.get("/api/gateway/v1/metrics").status_code == 401
    ok = client.get("/api/gateway/v1/metrics", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200
