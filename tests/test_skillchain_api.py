# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 27: Skillchain API."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.skillchain.api import create_skillchain_api


def test_api_endpoints(tmp_path: Path) -> None:
    client = TestClient(create_skillchain_api(tmp_path))
    assert client.get("/api/skillchain/v1/health").status_code == 200
    conformance = client.post("/api/skillchain/v1/packages/latest/conformance")
    assert conformance.status_code == 200
    assert "conformance" in conformance.json()
    scan = client.post("/api/skillchain/v1/packages/latest/scan")
    assert scan.json()["scan_result"]["status"] == "package_scan_passed"
    assert client.get("/api/skillchain/v1/metrics").status_code == 200


def test_api_auth(tmp_path: Path) -> None:
    client = TestClient(create_skillchain_api(tmp_path, token="secret"))
    assert client.get("/api/skillchain/v1/metrics").status_code == 401
    ok = client.get("/api/skillchain/v1/metrics", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200
