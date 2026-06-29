# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false, reportArgumentType=false
"""Tests for the remediation HTTP API (Phase 28)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.remediation.api import create_remediation_api

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "remediation"


def _client(tmp_path: Path) -> TestClient:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return TestClient(create_remediation_api(tmp_path))


def _import_sqli(client: TestClient) -> str:
    resp = client.post("/api/remediation/v1/import",
                       json={"format": "sarif", "path": str(_FIX / "codeql-sqli.sarif")})
    assert resp.status_code == 200
    return resp.json()["findings"][0]["finding_id"]


def test_health_and_import(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/remediation/v1/health").json()["status"] == "ok"
    fid = _import_sqli(client)
    assert fid.startswith("ctfnd_")
    findings = client.get("/api/remediation/v1/findings").json()
    assert len(findings) == 1


def test_full_flow(tmp_path: Path) -> None:
    client = _client(tmp_path)
    fid = _import_sqli(client)
    assert client.post(f"/api/remediation/v1/findings/{fid}/verify").status_code == 200
    assert client.post(f"/api/remediation/v1/findings/{fid}/plan").status_code == 200
    attempt = client.post(f"/api/remediation/v1/findings/{fid}/attempt", json={"scenario": "safe"})
    assert attempt.status_code == 200
    proof = client.get(f"/api/remediation/v1/findings/{fid}/proof").json()
    assert proof["verified"] is True


def test_proof_response_public_safe(tmp_path: Path) -> None:
    client = _client(tmp_path)
    fid = _import_sqli(client)
    client.post(f"/api/remediation/v1/findings/{fid}/attempt", json={"scenario": "safe"})
    text = client.get(f"/api/remediation/v1/findings/{fid}/proof").text
    assert "SELECT" not in text
    assert "app/db.py" not in text


def test_unknown_finding_404(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/remediation/v1/findings/ctfnd_missing").status_code == 404


def test_metrics_and_openapi(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/remediation/v1/metrics").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_auth_enforced(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    client = TestClient(create_remediation_api(tmp_path, token="t"))
    assert client.post("/api/remediation/v1/import",
                       json={"format": "sarif", "path": "x"}).status_code == 401
