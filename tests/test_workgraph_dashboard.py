# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 31: WorkGraph dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.workgraph.pipeline import build_proof, run_pipeline
from codetrials.workgraph.store import init_layout, save_latest
from tests.workgraph_fixtures import compiled


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    req, graph = compiled("payment")
    artifacts = run_pipeline(req, graph, repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "workgraph-proof.json", build_proof(artifacts).to_dict())
    return tmp_path


def test_workgraph_pages_load(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    assert client.get("/app/workgraph").status_code == 200
    for page in ("requirements", "graphs", "simulation", "routing", "execution", "verification",
                 "integration", "release-gate", "proofs", "playbooks", "metrics", "readiness"):
        assert client.get(f"/app/workgraph/{page}").status_code == 200, page


def test_no_forbidden_content(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    body = client.get("/app/workgraph/graphs").text
    for forbidden in ("@", "/Users/", "secret", "password"):
        assert forbidden not in body
