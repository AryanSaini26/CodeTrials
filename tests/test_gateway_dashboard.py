# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 26: Gateway dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard


def test_dashboard_routes(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))
    for path in ("/app/gateway", "/app/gateway/agents", "/app/gateway/tools",
                 "/app/gateway/calls", "/app/gateway/dataflows", "/app/gateway/quarantines",
                 "/app/gateway/proofs", "/app/gateway/readiness"):
        response = client.get(path)
        assert response.status_code == 200
        assert "Gateway" in response.text
