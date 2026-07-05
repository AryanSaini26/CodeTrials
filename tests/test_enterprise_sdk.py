# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 22: enterprise SDKs (Python + TypeScript)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.enterprise.api import create_enterprise_api

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def test_python_sdk_surface() -> None:
    from codetrials_enterprise import EnterpriseClient

    for method in ("init_enterprise", "get_enterprise_status", "build_enterprise_inventory",
                   "evaluate_enterprise_events", "build_enterprise_audit_log",
                   "get_enterprise_report", "verify_enterprise_proof", "get_enterprise_health"):
        assert hasattr(EnterpriseClient, method)


def test_python_sdk_against_testclient(tmp_path: Path) -> None:
    from codetrials_enterprise import EnterpriseClient

    app = create_enterprise_api(tmp_path)
    http = TestClient(app)
    client = EnterpriseClient(base_url="http://testserver")

    def _get(path: str) -> object:
        return http.get(path).json()

    def _post(path: str, payload: dict[str, object] | None = None) -> object:
        return http.post(path, json=payload or {}).json()

    client._get = _get  # type: ignore[method-assign]
    client._post = _post  # type: ignore[method-assign]

    assert client.init_enterprise()["initialized"] is True
    assert "initialized" in client.get_enterprise_status()
    inventory = client.build_enterprise_inventory()
    assert "coverage" in inventory
    health = client.get_enterprise_health()
    assert "healthy" in health


def test_typescript_sdk_present() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "enterprise.ts").read_text(encoding="utf-8")
    for method in ("initEnterprise", "buildEnterpriseInventory", "evaluateEnterpriseEvents",
                   "verifyEnterpriseProof", "getEnterpriseHealth"):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./enterprise.js" in index
