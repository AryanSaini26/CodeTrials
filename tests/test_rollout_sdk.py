# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 26: Rollout SDK (Python) drives the API contract."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.rollout.api import create_rollout_api
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.store import init_layout, save_latest
from tests.rollout_fixtures import org_evidence

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))
from codetrials_rollout import RolloutClient


class _ClientAdapter:
    """Route SDK urllib calls through a FastAPI TestClient."""

    def __init__(self, test_client: TestClient) -> None:
        self._client = test_client

    def get(self, path: str) -> object:
        return self._client.get(path).json()

    def post(self, path: str, payload: object) -> object:
        return self._client.post(path, json=payload).json()


def _wire(client: RolloutClient, test_client: TestClient) -> None:
    adapter = _ClientAdapter(test_client)
    client._get = lambda path: adapter.get(path)  # type: ignore[method-assign]
    client._post = lambda path, payload=None: adapter.post(path, payload or {})  # type: ignore[method-assign]


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    artifacts = run_pipeline(org_evidence(), repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "rollout-proof.json", build_proof(artifacts).to_dict())


def test_sdk_methods(tmp_path: Path) -> None:
    _seed(tmp_path)
    test_client = TestClient(create_rollout_api(tmp_path))
    client = RolloutClient(base_url="http://testserver")
    _wire(client, test_client)
    assert client.build_agent_census()["census_id"]
    assert client.get_rollout_adoption()["adoption_stage"]
    assert client.get_rollout_cost()["is_estimate"] is True
    assert client.get_rollout_risk()["overall_risk_bucket"]
    sim = client.simulate_rollout({"action": "expand_agent", "agent": "claude-code"})
    assert sim["rollout_simulation"]["action"] == "expand_agent"
    proof = client.get_rollout_proof()
    assert client.verify_rollout_proof(proof)["verified"] is True
