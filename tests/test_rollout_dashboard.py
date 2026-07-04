# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 24: Rollout Intelligence dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.store import init_layout, save_latest
from tests.rollout_fixtures import org_evidence


def _setup(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    artifacts = run_pipeline(org_evidence(), repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    save_latest(tmp_path, "rollout-proof.json", build_proof(artifacts).to_dict())
    return tmp_path


def test_rollout_pages_load(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    assert client.get("/app/rollout").status_code == 200
    for page in ("census", "adoption", "retention", "cost", "value", "review-burden", "risk",
                 "policy-compliance", "governance-gaps", "portfolio", "simulations",
                 "recommendations", "delegation-matrix", "proofs", "readiness"):
        resp = client.get(f"/app/rollout/{page}")
        assert resp.status_code == 200, page


def test_no_forbidden_content(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_setup(tmp_path)))
    body = client.get("/app/rollout/portfolio").text
    for forbidden in ("email", "@", "/Users/", "secret"):
        assert forbidden not in body
