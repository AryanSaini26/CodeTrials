# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 13: Evidence Router API and SDK surfaces."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.evidence_router.api import create_evidence_router_api
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import find_raw_router_keys
from codetrials.evidence_router.store import init_layout, save_latest

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))

_FINDING = {
    "source_system_category": "control_tower",
    "finding_category": "risk_drift",
    "severity_bucket": "critical",
    "proof_status_bucket": "valid",
}


def _assert_public(payload: object) -> None:
    assert find_forbidden_keys(payload) == []
    assert find_raw_router_keys(payload) == []


def _seed(root: Path) -> None:
    from codetrials.evidence_router.finding import normalize_finding

    init_layout(root)
    save_latest(root, "normalized-finding.json", normalize_finding(_FINDING))


def test_api_pipeline_endpoints(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_evidence_router_api(tmp_path))

    finding = client.post("/api/evidence-router/v1/finding/normalize", json=_FINDING)
    assert finding.status_code == 200
    _assert_public(finding.json())

    for path in ("/api/evidence-router/v1/evidence/link",
                 "/api/evidence-router/v1/normalize/ocsf",
                 "/api/evidence-router/v1/normalize/ecs",
                 "/api/evidence-router/v1/preview/slack",
                 "/api/evidence-router/v1/preview/jira",
                 "/api/evidence-router/v1/preview/linear",
                 "/api/evidence-router/v1/preview/github",
                 "/api/evidence-router/v1/preview/pagerduty"):
        response = client.post(path)
        assert response.status_code == 200, path
        _assert_public(response.json())

    decision = client.post(
        "/api/evidence-router/v1/route/decide", json={"profile": "slack-security"})
    assert decision.status_code == 200
    assert decision.json()["decision"]["route_state"]

    siem = client.post("/api/evidence-router/v1/preview/siem", json={"kind": "datadog"})
    assert siem.status_code == 200
    _assert_public(siem.json())


def test_api_health_report_readiness(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_evidence_router_api(tmp_path))
    for path in ("/api/evidence-router/v1/health", "/api/evidence-router/v1/report",
                 "/api/evidence-router/v1/readiness"):
        response = client.get(path)
        assert response.status_code == 200, path
        _assert_public(response.json())


def test_api_token_auth(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_evidence_router_api(tmp_path, token="s3cr3t"))
    assert client.get("/api/evidence-router/v1/health").status_code == 401
    ok = client.get("/api/evidence-router/v1/health", headers={"Authorization": "Bearer s3cr3t"})
    assert ok.status_code == 200


def test_python_sdk_local(tmp_path: Path) -> None:
    from codetrials_evidence_router import EvidenceRouterClient

    _seed(tmp_path)
    client = EvidenceRouterClient(repo_root=tmp_path)
    finding = client.normalize_finding(_FINDING)
    _assert_public(finding)
    client.link_evidence()
    client.decide_route("slack-security")
    client.normalize_ocsf()
    client.normalize_ecs()
    for preview in (client.preview_slack(), client.preview_jira(), client.preview_linear(),
                    client.preview_github(), client.preview_pagerduty(), client.preview_siem()):
        _assert_public(preview)
    proof = client.generate_export_proof()
    assert client.verify_export_proof()["verified"] is True
    _assert_public(proof)
    _assert_public(client.get_health())
    _assert_public(client.generate_report())


def test_python_sdk_requires_root_or_url() -> None:
    from codetrials_evidence_router import EvidenceRouterClient, EvidenceRouterSDKError

    client = EvidenceRouterClient(base_url="http://localhost:9")
    try:
        client._root()
    except EvidenceRouterSDKError:
        return
    raise AssertionError("expected EvidenceRouterSDKError for missing repo_root")


def test_typescript_sdk_present() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "evidence-router.ts").read_text(encoding="utf-8")
    assert "class EvidenceRouterClient" in ts
    for method in ("normalizeFinding", "decideRoute", "previewSlack", "verifyExportProof",
                   "getHealth", "generateReport"):
        assert method in ts, method
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./evidence-router.js" in index
