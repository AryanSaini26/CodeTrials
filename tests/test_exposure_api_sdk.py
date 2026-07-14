# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 14: exposure API and SDK surfaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.exposure.api import create_exposure_api
from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.store import init_layout
from tests.git_helpers import create_repository

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))
_FIX = _REPO / "fixtures" / "exposure"


def _write(root: Path, system: str, name: str, payload: object) -> None:
    latest = root / ".codetrials" / system / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / name).write_text(json.dumps(payload) + "\n", encoding="utf-8")


def _seed(root: Path) -> None:
    init_layout(root)
    # Seed source-system artifacts so the graph adapters produce a real exposure graph.
    _write(root, "identity", "agent-registry.json", {"agents": [
        {"agent_identity_hash": "h_agent", "credential_scope_bucket": "admin_like"}]})
    _write(root, "identity", "authorization-envelope.json", {
        "authorization_envelope_hash": "h_env", "agent_identity_hash": "h_agent",
        "credential_scope_bucket": "admin_like", "approval_status_bucket": "pending"})
    _write(root, "identity", "delegation-chain.json", {"delegations": [
        {"delegation_hash": "h_del", "delegate_agent_hash": "h_agent",
         "recursive_delegation_bucket": "high"}]})
    _write(root, "mcp_trust", "mcp-bom.json", {
        "server_hash": "h_server", "permission_risk_bucket": "high",
        "tool_hashes": ["h_tool1", "h_tool2"]})
    _write(root, "change", "change-record.json", {"change_hash": "h_change"})
    _write(root, "gateway", "gateway-decision.json", {"gateway_decision_bucket": "low",
                                                      "artifact_hash": "h_gw"})


def _assert_public(payload: object) -> None:
    assert find_forbidden_keys(payload if isinstance(payload, dict) else {}) == []


def test_api_full_pipeline(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_exposure_api(root))

    assert client.get("/api/exposure/v1/health").status_code == 200
    graph = client.post("/api/exposure/v1/graph/build")
    assert graph.status_code == 200
    _assert_public(graph.json())

    assert client.post("/api/exposure/v1/paths/enumerate").status_code == 200
    blast = client.post("/api/exposure/v1/blast-radius/simulate?scenario=compromised-agent")
    assert blast.status_code == 200
    assert client.post("/api/exposure/v1/chokepoints/find").status_code == 200
    assert client.post("/api/exposure/v1/policy-simulator/run").status_code == 200
    scorecard = client.post("/api/exposure/v1/scorecard/build")
    assert scorecard.status_code == 200
    assert client.post("/api/exposure/v1/remediation/plan").status_code == 200

    report = client.get("/api/exposure/v1/report")
    assert report.status_code == 200
    _assert_public(report.json())
    assert client.get("/api/exposure/v1/readiness").status_code == 200


def test_api_unknown_scenario_and_auth(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_exposure_api(root, token="secret"))

    assert client.post("/api/exposure/v1/graph/build").status_code == 401
    ok = client.post("/api/exposure/v1/graph/build", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200

    bad = client.post(
        "/api/exposure/v1/blast-radius/simulate?scenario=nope",
        headers={"Authorization": "Bearer secret"})
    assert bad.status_code == 404


def test_python_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_exposure import ExposureClient

    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = ExposureClient(repo_root=str(root))

    assert client.build_graph()["reason_code"] == "EXPOSURE_GRAPH_READY"
    assert client.enumerate_paths()["reason_code"] == "EXPOSURE_PATHS_READY"
    assert client.simulate_blast_radius()["scenario"] == "compromised-agent"
    client.find_chokepoints()
    client.run_policy_simulation()
    scorecard = client.build_scorecard()
    assert "overall_exposure_bucket" in scorecard
    client.plan_remediation()
    client.build_evidence_bundle()
    proof = client.generate_proof()
    assert proof["proof_status"] == "exposure_proof_valid"
    assert client.verify_proof()["verified"] is True
    report = client.generate_report()
    _assert_public(report)


def test_python_sdk_errors(tmp_path: Path) -> None:
    from codetrials_exposure import ExposureClient, ExposureSDKError

    remote = ExposureClient(base_url="http://localhost:9/api")
    assert remote.repo_root is None
    try:
        remote.build_evidence_bundle()
    except ExposureSDKError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ExposureSDKError")


def test_typescript_sdk_present() -> None:
    ts = _REPO / "sdk" / "typescript" / "src" / "exposure.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    assert "ExposureClient" in text
    assert "/api/exposure/v1/graph/build" in text
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./exposure.js" in index
