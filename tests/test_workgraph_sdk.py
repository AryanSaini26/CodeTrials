# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 33: WorkGraph SDK (Python) drives the API contract."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.workgraph.api import create_workgraph_api
from codetrials.workgraph.pipeline import build_proof, run_pipeline
from codetrials.workgraph.store import init_layout, save_latest
from tests.workgraph_fixtures import compiled

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))
from codetrials_workgraph import WorkGraphClient


def _wire(client: WorkGraphClient, test_client: TestClient) -> None:
    client._get = lambda path: test_client.get(path).json()  # type: ignore[method-assign]
    client._post = lambda path, payload=None: test_client.post(  # type: ignore[method-assign]
        path, json=payload or {}).json()


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    req, graph = compiled("feature")
    artifacts = run_pipeline(req, graph, repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "requirement.json", req.to_dict())
    save_latest(tmp_path, "workgraph.json", graph.to_dict())
    save_latest(tmp_path, "workgraph-proof.json", build_proof(artifacts).to_dict())


def test_sdk_methods(tmp_path: Path) -> None:
    _seed(tmp_path)
    test_client = TestClient(create_workgraph_api(tmp_path))
    client = WorkGraphClient(base_url="http://testserver")
    _wire(client, test_client)
    assert client.compile_workgraph({"text": "Implement a backend API endpoint"})["workgraph"]
    assert client.simulate_workgraph()["simulation"]
    assert client.route_workgraph_nodes()["node_routing"]
    assert client.run_workgraph()["graph_status"]
    proof = client.get_workgraph_proof()
    assert client.verify_workgraph_proof(proof)["verified"] is True
