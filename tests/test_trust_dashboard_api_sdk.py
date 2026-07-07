# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 28-30: Trust dashboard routes, API endpoints, and SDK surface."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.trust.api import create_trust_api
from codetrials.trust.store import init_layout, save_latest

_PAGES = (
    "/app/trust",
    "/app/trust/evidence",
    "/app/trust/inventory",
    "/app/trust/controls",
    "/app/trust/frameworks",
    "/app/trust/score",
    "/app/trust/gaps",
    "/app/trust/roadmap",
    "/app/trust/questionnaires",
    "/app/trust/trust-center",
    "/app/trust/audit-package",
    "/app/trust/exceptions",
    "/app/trust/proofs",
    "/app/trust/reports",
    "/app/trust/metrics",
    "/app/trust/readiness",
)


def _seed(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "governance-inventory.json", {
        "present_count": 12, "items": [
            {"category": "agent", "present": True, "coverage_bucket": "high"}]})
    save_latest(tmp_path, "trust-score.json", {"overall_bucket": "medium", "trust_state": "x"})


# --- dashboard --------------------------------------------------------------

def test_all_trust_pages_render(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    for page in _PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        assert "trust" in response.text.lower() or "Trust" in response.text


def test_inventory_page_shows_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert "agent" in client.get("/app/trust/inventory").text


def test_pages_no_forbidden_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    assert "password" not in client.get("/app/trust").text.lower()


# --- API --------------------------------------------------------------------

def test_api_controls_and_metrics(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_trust_api(tmp_path))
    controls = client.get("/api/trust/v1/controls")
    assert controls.status_code == 200
    assert controls.json()["kind"] == "trust_control_library"
    metrics = client.get("/api/trust/v1/metrics")
    assert metrics.json()["mode"] == "local_demo"


def test_api_pipeline(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_trust_api(tmp_path))
    assert client.post("/api/trust/v1/evidence/index").status_code == 200
    assert client.post("/api/trust/v1/inventory/build").status_code == 200
    assert client.post("/api/trust/v1/controls/evaluate").status_code == 200
    mapping = client.post("/api/trust/v1/frameworks/map", json={"framework": "iso-42001"})
    assert mapping.status_code == 200
    assert client.get("/api/trust/v1/score").status_code == 200


def test_api_auth_enforced(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_trust_api(tmp_path, token="secret"))
    assert client.post("/api/trust/v1/evidence/index").status_code == 401
    ok = client.post("/api/trust/v1/evidence/index", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_api_bad_framework(tmp_path: Path) -> None:
    init_layout(tmp_path)
    client = TestClient(create_trust_api(tmp_path))
    client.post("/api/trust/v1/controls/evaluate")
    bad = client.post("/api/trust/v1/frameworks/map", json={"framework": "nope"})
    assert bad.status_code == 400


# --- SDK --------------------------------------------------------------------

def test_python_sdk_surface() -> None:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))
    from codetrials_trust import TrustClient

    client = TrustClient(base_url="http://localhost:9")
    for method in (
        "index_trust_evidence", "verify_trust_evidence_index", "build_trust_inventory",
        "evaluate_trust_controls", "map_trust_framework", "get_trust_score", "analyze_trust_gaps",
        "generate_trust_roadmap", "generate_trust_questionnaire", "answer_trust_questionnaire",
        "generate_trust_center", "generate_trust_audit_package", "get_trust_proof",
        "verify_trust_proof", "get_trust_metrics",
    ):
        assert callable(getattr(client, method))


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "trust.ts"
    text = ts.read_text(encoding="utf-8")
    assert "class TrustClient" in text
    for method in (
        "indexTrustEvidence", "mapTrustFramework", "verifyTrustProof", "getTrustMetrics",
    ):
        assert method in text
    index = ts.parent / "index.ts"
    assert 'export * from "./trust.js";' in index.read_text(encoding="utf-8")
