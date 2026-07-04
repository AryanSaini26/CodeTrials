# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 32: WorkGraph API endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.workgraph.api import create_workgraph_api
from codetrials.workgraph.pipeline import build_proof, run_pipeline
from codetrials.workgraph.store import init_layout, save_latest
from tests.workgraph_fixtures import compiled, requirement_text


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    req, graph = compiled("feature")
    artifacts = run_pipeline(req, graph, repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "requirement.json", req.to_dict())
    save_latest(tmp_path, "workgraph.json", graph.to_dict())
    save_latest(tmp_path, "workgraph-proof.json", build_proof(artifacts).to_dict())


def test_health_and_compile(tmp_path: Path) -> None:
    client = TestClient(create_workgraph_api(tmp_path))
    assert client.get("/api/workgraph/v1/health").json()["status"] == "ok"
    resp = client.post("/api/workgraph/v1/compile", json={"text": requirement_text("feature")})
    assert resp.status_code == 200
    assert resp.json()["workgraph"]["nodes"]


def test_pipeline_endpoints(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_workgraph_api(tmp_path))
    assert client.post("/api/workgraph/v1/graphs/latest/simulate").status_code == 200
    assert client.post("/api/workgraph/v1/graphs/latest/route").status_code == 200
    assert client.post("/api/workgraph/v1/graphs/latest/run").status_code == 200
    assert client.post("/api/workgraph/v1/graphs/latest/verify").status_code == 200
    assert client.post("/api/workgraph/v1/graphs/latest/release-gate").status_code == 200
    proof = client.get("/api/workgraph/v1/graphs/latest/proof").json()
    verify = client.post(f"/api/workgraph/v1/proofs/{proof['proof_id']}/verify", json=proof)
    assert verify.json()["verified"] is True


def test_auth_required(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_workgraph_api(tmp_path, token="secret"))
    assert client.get("/api/workgraph/v1/metrics").status_code == 401
