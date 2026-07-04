# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 25: Rollout Intelligence API endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.rollout.api import create_rollout_api
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.store import init_layout, save_latest
from tests.rollout_fixtures import load_histories, org_evidence


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    artifacts = run_pipeline(org_evidence(), repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "rollout-proof.json", build_proof(artifacts).to_dict())


def test_health_and_collect(tmp_path: Path) -> None:
    client = TestClient(create_rollout_api(tmp_path))
    assert client.get("/api/rollout/v1/health").json()["status"] == "ok"
    pr, rel, inc = load_histories()
    resp = client.post("/api/rollout/v1/collect",
                       json={"pr_history": pr, "release_history": rel, "incident_history": inc})
    assert resp.status_code == 200
    assert resp.json()["collected_evidence"]["rows"]


def test_analysis_endpoints(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_rollout_api(tmp_path))
    for path in ("census", "adoption", "retention", "cost", "value", "risk",
                 "policy-compliance", "governance-gaps", "recommendations"):
        assert client.get(f"/api/rollout/v1/{path}").status_code == 200


def test_simulate_and_proof(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_rollout_api(tmp_path))
    sim = client.post("/api/rollout/v1/simulate",
                      json={"action": "expand_agent", "agent": "claude-code"})
    assert sim.json()["rollout_simulation"]["action"] == "expand_agent"
    proof = client.get("/api/rollout/v1/proofs/latest").json()
    verify = client.post(f"/api/rollout/v1/proofs/{proof['proof_id']}/verify", json=proof)
    assert verify.json()["verified"] is True


def test_auth_required_when_token_set(tmp_path: Path) -> None:
    client = TestClient(create_rollout_api(tmp_path, token="secret"))
    assert client.get("/api/rollout/v1/census").status_code == 401
