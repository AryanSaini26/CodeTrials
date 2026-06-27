# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.intelligence.ingestion import (
    IngestionError,
    IntelligenceStore,
    org_hash,
    verify_receipt,
)


def _valid_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": "c1", "created_at": "2026-07-01T00:00:00+00:00",
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": "claude", "agent_vendor_category": "anthropic",
        "policy_decision": "block", "finding_categories": ["ci_weakening"],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "fail",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }
    payload.update(overrides)
    return payload


def test_valid_contribution_accepted(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    receipt = store.ingest(_valid_payload())
    assert store.count() == 1
    assert verify_receipt(receipt) is True
    assert receipt.org_hash == org_hash("local")


def test_invalid_payload_rejected(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    with pytest.raises(IngestionError):
        store.ingest(_valid_payload(risk_score_bucket="nonsense"))
    assert store.count() == 0


def test_forbidden_fields_rejected(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    with pytest.raises(IngestionError):
        store.ingest(_valid_payload(file_path="/etc/passwd"))
    assert store.count() == 0


def test_receipt_tamper_detected(tmp_path: Path) -> None:
    from dataclasses import replace

    store = IntelligenceStore(tmp_path / "intel.db")
    receipt = store.ingest(_valid_payload())
    spoofed = replace(receipt, org_hash="someone-else")
    assert verify_receipt(spoofed) is False


def test_findings_and_actions_stored(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    store.ingest(_valid_payload())
    with store.connect() as conn:
        findings = conn.execute("SELECT * FROM intelligence_findings").fetchall()
        actions = conn.execute("SELECT * FROM intelligence_runtime_actions").fetchall()
    assert len(findings) == 1
    assert findings[0]["severity_bucket"] == "high"
    assert len(actions) == 1


def test_status_lookup(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    store.ingest(_valid_payload(contribution_id="lookup-me"))
    status = store.get_status("lookup-me")
    assert status is not None
    assert status["status"] == "accepted"
    assert store.get_status("missing") is None


def test_local_mode_no_cloud(tmp_path: Path) -> None:
    # Ingestion works entirely offline with no network configuration.
    store = IntelligenceStore(tmp_path / "intel.db")
    store.ingest(_valid_payload())
    assert len(store.all_contributions()) == 1


def test_api_endpoints(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.intelligence.api import create_intelligence_api

    client = TestClient(create_intelligence_api(tmp_path / "api.db"))
    assert client.get("/api/intelligence/v1/health").json()["status"] == "ok"
    assert client.get("/api/intelligence/v1/schemas/current").json()["schema_version"] == "1.0"

    response = client.post("/api/intelligence/v1/contributions", json=_valid_payload())
    assert response.status_code == 200
    body = response.json()
    assert "signature" in body

    bad = client.post("/api/intelligence/v1/contributions", json=_valid_payload(diff="leak"))
    assert bad.status_code == 400

    status = client.get("/api/intelligence/v1/contributions/c1/status")
    assert status.status_code == 200


def test_api_auth_required(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.intelligence.api import create_intelligence_api

    client = TestClient(create_intelligence_api(tmp_path / "api.db", token="secret"))
    unauth = client.post("/api/intelligence/v1/contributions", json=_valid_payload())
    assert unauth.status_code == 401
    auth = client.post(
        "/api/intelligence/v1/contributions", json=_valid_payload(),
        headers={"Authorization": "Bearer secret"},
    )
    assert auth.status_code == 200
