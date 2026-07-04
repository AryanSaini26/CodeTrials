# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 26: Skillchain dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard


def test_dashboard_routes(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))
    for path in ("/app/skillchain", "/app/skillchain/packages", "/app/skillchain/conformance",
                 "/app/skillchain/scans", "/app/skillchain/advisories",
                 "/app/skillchain/revocations", "/app/skillchain/proofs",
                 "/app/skillchain/readiness"):
        response = client.get(path)
        assert response.status_code == 200
        assert "Skillchain" in response.text
