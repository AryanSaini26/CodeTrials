# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Batch 16: Agentic Change Assurance API and SDK."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient

from codetrials.change.api import create_change_api
from codetrials.change.common import find_forbidden_keys
from codetrials.change.proof import build_proof
from codetrials.change.store import load_latest
from codetrials.dashboard import create_dashboard

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))

_CHANGE_FIXTURE: dict[str, object] = {
    "change_id": "chg-demo-api",
    "pr_number": 77,
    "change_type": "bugfix",
    "agent_category": "claude_code",
    "session": "sess-api",
    "source_system": "github",
    "author": "agent",
    "lines_changed": 90,
    "touched_surface": "moderate",
    "ci_status": "passed",
    "review_status": "pending",
    "sensitive_area": "medium",
    "label": "local_demo",
}

_SCANNER_FIXTURE: dict[str, object] = {
    "scanners": [
        {
            "scanner": "snyk",
            "status": "passed",
            "issue_count": 0,
            "highest_severity": "none",
            "freshness": "fresh",
            "scope": "full",
            "blocking": "advisory",
        }
    ]
}


def _api_flow(client: TestClient) -> None:
    endpoints: tuple[tuple[str, dict[str, object]], ...] = (
        ("/api/change/v1/record", _CHANGE_FIXTURE),
        ("/api/change/v1/scanner-evidence", _SCANNER_FIXTURE),
        ("/api/change/v1/context/link", {}),
        ("/api/change/v1/conflicts/analyze", {}),
        ("/api/change/v1/policy/evaluate", {}),
        ("/api/change/v1/evidence/build", {}),
        ("/api/change/v1/provenance/export", {}),
    )
    for route, payload in endpoints:
        response = client.post(route, json=payload)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["schema_version"] == "3.3"
        assert body["label"] == "local_demo"
        assert "source-free" in body["privacy"]
        assert find_forbidden_keys(body) == []


def test_change_api_dashboard_flow_and_openapi(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))

    _api_flow(client)
    recommendation = client.get("/api/change/v1/recommendation").json()
    report = client.get("/api/change/v1/report").json()

    assert recommendation["recommendation"] == "insufficient_evidence"
    assert report["state"] == "change_report_ready"
    assert "/api/change/v1/record" in client.get("/openapi.json").text


def test_change_api_auth_private_input_and_proof_verify(tmp_path: Path) -> None:
    client = TestClient(create_change_api(tmp_path, token="change-token"))

    assert client.get("/api/change/v1/health").status_code == 401
    ok = client.get("/api/change/v1/health", headers={"authorization": "Bearer change-token"})
    assert ok.status_code == 200

    rejected = client.post(
        "/api/change/v1/record",
        json={"raw_diff": "secret should not echo", "email": "buyer@example.invalid"},
        headers={"authorization": "Bearer change-token"},
    )
    assert rejected.status_code == 400
    assert "secret should not echo" not in rejected.text
    assert "buyer@example.invalid" not in rejected.text

    headers = {"authorization": "Bearer change-token"}
    for route, payload in (
        ("/api/change/v1/record", _CHANGE_FIXTURE),
        ("/api/change/v1/scanner-evidence", _SCANNER_FIXTURE),
        ("/api/change/v1/context/link", {}),
        ("/api/change/v1/conflicts/analyze", {}),
        ("/api/change/v1/policy/evaluate", {}),
        ("/api/change/v1/evidence/build", {}),
        ("/api/change/v1/provenance/export", {}),
    ):
        assert client.post(route, json=payload, headers=headers).status_code == 200

    artifacts = {
        name: value
        for name in (
            "change-record.json",
            "scanner-evidence.json",
            "agentic-context.json",
            "coactive-change-risk.json",
            "change-policy-decision.json",
            "change-evidence-bundle.json",
        )
        if (value := load_latest(tmp_path, name)) is not None
    }
    proof = build_proof(artifacts).to_dict()
    verified = client.post("/api/change/v1/proof/verify", json=proof, headers=headers)
    assert verified.status_code == 200
    assert verified.json()["valid"] is True


def test_python_change_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_change import ChangeClient

    client = ChangeClient(repo_root=tmp_path)

    record = client.ingest_change_record(_CHANGE_FIXTURE)
    assert record["state"] == "change_record_ready"
    assert client.ingest_scanner_evidence(_SCANNER_FIXTURE)["state"] == "change_requires_review"
    assert (
        client.link_agentic_context(str(record["change_hash"]))["state"]
        == "change_context_missing"
    )
    assert client.analyze_conflicts()["state"] == "change_requires_review"
    policy = client.evaluate_policy()
    assert policy["recommendation"] == "insufficient_evidence"
    assert client.build_evidence_bundle()["state"] == "change_requires_review"
    assert client.export_provenance()["state"] == "change_requires_review"
    proof = client.generate_change_proof()
    assert client.verify_change_proof(proof)["valid"] is True
    assert client.generate_change_report()["state"] == "change_report_ready"
    assert client.get_recommendation()["recommendation"] == "insufficient_evidence"


def test_python_change_sdk_remote_paths(monkeypatch: object) -> None:
    from codetrials_change import ChangeClient

    calls: list[tuple[str, str, dict[str, object] | None]] = []

    def fake_get(self: Any, path: str) -> dict[str, object]:
        calls.append(("GET", path, None))
        return {"path": path}

    def fake_post(
        self: Any,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        calls.append(("POST", path, payload))
        return {"path": path, "payload": payload or {}}

    monkeypatch_obj = cast(Any, monkeypatch)
    monkeypatch_obj.setattr(ChangeClient, "_get", fake_get)
    monkeypatch_obj.setattr(ChangeClient, "_post", fake_post)
    client = ChangeClient(base_url="http://127.0.0.1:8765")

    client.ingest_change_record(_CHANGE_FIXTURE)
    client.ingest_scanner_evidence(_SCANNER_FIXTURE)
    client.link_agentic_context("chg")
    client.analyze_conflicts({"coactive_changes_present": False})
    client.evaluate_policy()
    client.build_evidence_bundle()
    client.export_provenance()
    client.verify_change_proof({"proof_id": "ctchgpf_demo"})
    client.generate_change_report()
    client.get_recommendation()

    assert ("POST", "/api/change/v1/record", _CHANGE_FIXTURE) in calls
    assert ("POST", "/api/change/v1/scanner-evidence", _SCANNER_FIXTURE) in calls
    assert ("POST", "/api/change/v1/context/link", {"change_hash": "chg"}) in calls
    assert (
        "POST",
        "/api/change/v1/conflicts/analyze",
        {"coactive_changes_present": False},
    ) in calls
    assert ("POST", "/api/change/v1/policy/evaluate", None) in calls
    assert ("POST", "/api/change/v1/evidence/build", None) in calls
    assert ("POST", "/api/change/v1/provenance/export", None) in calls
    assert ("POST", "/api/change/v1/proof/verify", {"proof_id": "ctchgpf_demo"}) in calls
    assert ("GET", "/api/change/v1/report", None) in calls
    assert ("GET", "/api/change/v1/recommendation", None) in calls


def test_typescript_change_sdk_surface() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "change.ts").read_text(encoding="utf-8")
    for method in (
        "ingestChangeRecord",
        "ingestScannerEvidence",
        "linkAgenticContext",
        "analyzeConflicts",
        "evaluatePolicy",
        "buildEvidenceBundle",
        "exportProvenance",
        "verifyChangeProof",
        "generateChangeReport",
        "getRecommendation",
    ):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./change.js";' in index
