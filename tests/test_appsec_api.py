# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Tests for the AppSec Digital Twin + Validation Lab API (Phase 28)."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.appsec_twin.api import create_appsec_api
from codetrials.validation.api import create_validation_api

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec" / "fastapi-app"


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    shutil.copytree(_FIX, tmp_path / "app")
    return tmp_path


def test_health_and_discover(tmp_path: Path) -> None:
    client = TestClient(create_appsec_api(_repo(tmp_path)))
    assert client.get("/api/appsec-twin/v1/health").json()["status"] == "ok"
    create = client.post("/api/appsec-twin/v1/twins")
    assert create.status_code == 200
    twin_id = create.json()["twin_id"]
    discover = client.post(f"/api/appsec-twin/v1/twins/{twin_id}/discover")
    assert discover.status_code == 200
    assert discover.json()["route_count"] >= 1


def test_campaign_run_and_proof(tmp_path: Path) -> None:
    client = TestClient(create_validation_api(_repo(tmp_path)))
    client.post("/api/appsec-twin/v1/twins")
    client.post("/api/appsec-twin/v1/twins/x/discover")
    campaign = client.post("/api/validation/v1/campaigns", json={"category": "idor"})
    assert campaign.status_code == 200
    cid = campaign.json()["campaign_id"]
    run = client.post(f"/api/validation/v1/campaigns/{cid}/run")
    assert run.status_code == 200
    run_id = run.json()["run_id"]
    graph = client.get(f"/api/validation/v1/runs/{run_id}/exploit-graph")
    assert graph.status_code == 200
    proof = client.post(f"/api/validation/v1/proofs/{run_id}/verify")
    assert proof.status_code == 200
    assert proof.json()["verified"] is True


def test_auth_token_enforced(tmp_path: Path) -> None:
    client = TestClient(create_appsec_api(_repo(tmp_path), token="secret"))
    assert client.post("/api/appsec-twin/v1/twins").status_code == 401
    ok = client.post("/api/appsec-twin/v1/twins", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_no_raw_paths_in_responses(tmp_path: Path) -> None:
    client = TestClient(create_appsec_api(_repo(tmp_path)))
    client.post("/api/appsec-twin/v1/twins")
    body = client.post("/api/appsec-twin/v1/twins/x/discover").text
    assert "/users/" not in body
    assert "/admin/" not in body
