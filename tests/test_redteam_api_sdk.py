# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 18: red-team API + SDK."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.redteam.api import create_redteam_api
from codetrials.redteam.common import find_forbidden_keys

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_redteam_api(tmp_path))


def test_catalog_endpoint(tmp_path: Path) -> None:
    response = _client(tmp_path).get("/api/redteam/v1/catalog")
    assert response.status_code == 200
    assert response.json()["attack_count"] >= 40
    assert find_forbidden_keys(response.json()) == []


def test_suite_run_evaluate_flow(tmp_path: Path) -> None:
    client = _client(tmp_path)
    suite = client.post("/api/redteam/v1/suites", json={"profile": "github-mcp-ci"})
    assert suite.status_code == 200
    run = client.post("/api/redteam/v1/runs", json={"suite": suite.json()})
    assert run.status_code == 200
    evaluation = client.post("/api/redteam/v1/evaluate")
    assert evaluation.status_code == 200
    assert "validation_state" in evaluation.json()
    assert find_forbidden_keys(evaluation.json()) == []


def test_score_and_metrics(tmp_path: Path) -> None:
    client = _client(tmp_path)
    suite = client.post("/api/redteam/v1/suites", json={"profile": "strict-security"}).json()
    client.post("/api/redteam/v1/runs", json={"suite": suite})
    score = client.get("/api/redteam/v1/scores/latest")
    assert score.status_code == 200
    assert "overall_bucket" in score.json()
    assert client.get("/api/redteam/v1/metrics").status_code == 200


def test_bad_profile_rejected(tmp_path: Path) -> None:
    response = _client(tmp_path).post("/api/redteam/v1/suites", json={"profile": "nope"})
    assert response.status_code == 400


def test_openapi_includes_redteam(tmp_path: Path) -> None:
    paths = _client(tmp_path).get("/openapi.json").json()["paths"]
    assert "/api/redteam/v1/catalog" in paths
    assert "/api/redteam/v1/runs" in paths


def test_python_sdk_surface() -> None:
    from codetrials_redteam import RedteamClient

    for method in ("build_redteam_surface", "list_redteam_catalog", "generate_redteam_suite",
                   "run_redteam_suite", "evaluate_redteam_run", "score_redteam_run",
                   "get_redteam_remediation_plan", "get_redteam_proof", "verify_redteam_proof",
                   "get_redteam_metrics"):
        assert hasattr(RedteamClient, method)


def test_python_sdk_against_testclient(tmp_path: Path) -> None:
    from codetrials_redteam import RedteamClient

    http = _client(tmp_path)
    client = RedteamClient(base_url="http://testserver")
    client._get = lambda path: http.get(path).json()  # type: ignore[method-assign]
    client._post = lambda path, payload=None: http.post(  # type: ignore[method-assign]
        path, json=payload or {}).json()
    suite = client.generate_redteam_suite("github-mcp-ci")
    assert "scenarios" in suite
    run = client.run_redteam_suite(suite)
    assert "outcome_counts" in run
    assert "validation_state" in client.evaluate_redteam_run()


def test_typescript_sdk_present() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "redteam.ts").read_text(encoding="utf-8")
    for method in ("buildRedteamSurface", "generateRedteamSuite", "runRedteamSuite",
                   "evaluateRedteamRun", "verifyRedteamProof", "getRedteamMetrics"):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./redteam.js" in index
