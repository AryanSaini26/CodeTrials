# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 13: Control Tower API and SDK surfaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.control_tower.api import create_control_tower_api
from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.store import init_layout
from tests.git_helpers import create_repository

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _write(root: Path, system: str, name: str, payload: object) -> None:
    latest = root / ".codetrials" / system / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / name).write_text(json.dumps(payload) + "\n", encoding="utf-8")


def _seed(root: Path) -> None:
    init_layout(root)
    _write(root, "exposure", "exposure-scorecard.json", {"overall_exposure_bucket": "high"})
    _write(root, "exposure", "agentic-exposure-proof.json",
           {"proof_status": "exposure_proof_valid"})
    _write(root, "identity", "identity-policy-decision.json", {"overall_risk_bucket": "high"})
    _write(root, "mcp_trust", "mcp-policy-decision.json", {"risk_bucket": "medium"})
    _write(root, "change", "change-policy-decision.json", {"confidence_bucket": "medium"})
    _write(root, "gateway", "gateway-decision.json", {"gateway_decision_bucket": "low"})
    _write(root, "adr", "adr-detection.json", {"adr_detection_bucket": "low"})
    _write(root, "trust", "trust-gaps.json", {"trust_gap_bucket": "low"})


def _assert_public(payload: object) -> None:
    assert find_forbidden_keys(payload if isinstance(payload, dict) else {}) == []


def test_api_full_pipeline(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_control_tower_api(root))

    assert client.get("/api/control-tower/v1/health").status_code == 200
    snap = client.post("/api/control-tower/v1/snapshot/create")
    assert snap.status_code == 200
    _assert_public(snap.json())
    for path in (
        "/api/control-tower/v1/drift/compare", "/api/control-tower/v1/controls/validate",
        "/api/control-tower/v1/slo/evaluate", "/api/control-tower/v1/triage/prioritize",
        "/api/control-tower/v1/remediation/mobilize", "/api/control-tower/v1/alerts/preview",
        "/api/control-tower/v1/tickets/preview",
    ):
        assert client.post(path).status_code == 200
    report = client.get("/api/control-tower/v1/report")
    assert report.status_code == 200
    _assert_public(report.json())
    assert client.get("/api/control-tower/v1/digest/weekly").status_code == 200
    assert client.get("/api/control-tower/v1/readiness").status_code == 200


def test_api_auth(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = TestClient(create_control_tower_api(root, token="secret"))
    assert client.post("/api/control-tower/v1/snapshot/create").status_code == 401
    ok = client.post(
        "/api/control-tower/v1/snapshot/create", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_python_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_control_tower import ControlTowerClient

    root = create_repository(tmp_path / "repo")
    _seed(root)
    client = ControlTowerClient(repo_root=str(root))

    assert client.create_snapshot()["reason_code"] == "CONTROL_TOWER_SNAPSHOT_READY"
    client.compare_drift()
    assert client.validate_controls()["reason_code"] in (
        "CONTROL_TOWER_CONTROLS_READY", "CONTROL_TOWER_CONTROL_FAILING")
    client.evaluate_slo()
    client.prioritize_triage()
    client.mobilize_remediation()
    client.preview_alerts()
    client.preview_tickets()
    client.build_evidence_bundle()
    proof = client.generate_proof()
    assert proof["proof_status"] == "control_tower_proof_valid"
    assert client.verify_proof()["verified"] is True
    report = client.generate_report()
    _assert_public(report)
    digest = client.generate_weekly_digest()
    _assert_public(digest)


def test_python_sdk_errors(tmp_path: Path) -> None:
    from codetrials_control_tower import ControlTowerClient, ControlTowerSDKError

    remote = ControlTowerClient(base_url="http://localhost:9/api")
    assert remote.repo_root is None
    try:
        remote.build_evidence_bundle()
    except ControlTowerSDKError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ControlTowerSDKError")


def test_typescript_sdk_present() -> None:
    ts = _REPO / "sdk" / "typescript" / "src" / "control-tower.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    assert "ControlTowerClient" in text
    assert "/api/control-tower/v1/snapshot/create" in text
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./control-tower.js" in index
