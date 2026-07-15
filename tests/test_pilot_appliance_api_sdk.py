# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 14: Assessment API and SDK surfaces."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.pilot_appliance.api import create_assessment_api
from codetrials.pilot_appliance.common import find_forbidden_keys
from codetrials.pilot_appliance.privacy import find_raw_pilot_keys
from codetrials.pilot_appliance.scope import default_scope
from codetrials.pilot_appliance.store import ASSESSMENT_STORE

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _assert_public(payload: object) -> None:
    assert find_forbidden_keys(payload) == []
    assert find_raw_pilot_keys(payload) == []


def _seed(root: Path) -> None:
    ASSESSMENT_STORE.init_layout(root)
    ASSESSMENT_STORE.save_latest(root, "assessment-scope.yaml", default_scope())
    latest = root / ".codetrials" / "control-tower" / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / "control-tower-proof.json").write_text(
        '{"proof_status": "valid", "proof_signature": "x"}', encoding="utf-8")


def test_api_pipeline(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_assessment_api(tmp_path))
    assert client.post("/api/assessment/v1/scope/validate").status_code == 200
    for path in ("/api/assessment/v1/connect/plan", "/api/assessment/v1/connect/doctor",
                 "/api/assessment/v1/run", "/api/assessment/v1/findings/collect",
                 "/api/assessment/v1/findings/review", "/api/assessment/v1/remediation/roadmap",
                 "/api/assessment/v1/evidence/package"):
        response = client.post(path)
        assert response.status_code == 200, path
        _assert_public(response.json())
    verify = client.post("/api/assessment/v1/proof/verify")
    assert verify.status_code == 200


def test_api_reports_and_readiness(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_assessment_api(tmp_path))
    for path in ("/api/assessment/v1/report", "/api/assessment/v1/executive-summary",
                 "/api/assessment/v1/security-review-package", "/api/assessment/v1/success-summary",
                 "/api/assessment/v1/readiness"):
        response = client.get(path)
        assert response.status_code == 200, path
        _assert_public(response.json())


def test_api_token_auth(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_assessment_api(tmp_path, token="s3cr3t"))
    assert client.get("/api/assessment/v1/readiness").status_code == 401
    ok = client.get("/api/assessment/v1/readiness", headers={"Authorization": "Bearer s3cr3t"})
    assert ok.status_code == 200


def test_python_sdk_local(tmp_path: Path) -> None:
    from codetrials_assessment import AssessmentClient

    _seed(tmp_path)
    client = AssessmentClient(repo_root=tmp_path)
    assert client.validate_scope()["valid"]
    client.build_connection_plan()
    client.run_connection_doctor()
    client.run_assessment()
    client.collect_findings()
    client.review_finding()
    _assert_public(client.build_remediation_roadmap())
    pkg = client.build_evidence_package()
    _assert_public(pkg["bundle"])
    assert client.verify_assessment_proof()["verified"] in (True, False)
    _assert_public(client.generate_report())
    _assert_public(client.generate_security_review_package())
    _assert_public(client.generate_success_summary())
    assert "renewal proposal" in client.generate_renewal_proposal().lower()


def test_python_sdk_requires_root() -> None:
    from codetrials_assessment import AssessmentClient, AssessmentSDKError

    client = AssessmentClient(base_url="http://localhost:9")
    try:
        client._root()
    except AssessmentSDKError:
        return
    raise AssertionError("expected AssessmentSDKError")


def test_typescript_sdk_present() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "assessment.ts").read_text(encoding="utf-8")
    assert "class AssessmentClient" in ts
    for method in ("validateScope", "runAssessment", "collectFindings", "verifyAssessmentProof",
                   "generateReport", "generateSuccessSummary"):
        assert method in ts, method
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./assessment.js" in index
