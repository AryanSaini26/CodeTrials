# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false
"""Tests for the remediation SDKs (Phase 29)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.remediation.api import create_remediation_api

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_remediation import RemediationClient  # noqa: E402

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "remediation"


class _Backed(RemediationClient):
    def __init__(self, client: TestClient) -> None:
        super().__init__(base_url="http://testserver")
        self._client = client

    def _get(self, path: str) -> object:  # type: ignore[override]
        return self._client.get(path).json()

    def _post(self, path: str, payload: dict[str, object]) -> object:  # type: ignore[override]
        return self._client.post(path, json=payload).json()


def _sdk(tmp_path: Path) -> _Backed:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return _Backed(TestClient(create_remediation_api(tmp_path)))


def test_full_sdk_flow(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    imported = client.import_findings("sarif", str(_FIX / "codeql-sqli.sarif"))
    assert imported["imported"] == 1
    findings = client.list_findings()
    fid = str(findings[0]["finding_id"])
    assert client.verify_finding(fid)["verification_status"]
    assert client.create_remediation_plan(fid)["plan_id"]
    assert client.run_remediation_attempt(fid, "safe")["attempt_id"]
    proof = client.get_remediation_proof(fid)
    assert client.verify_remediation_proof(proof) is True


def test_metrics(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    client.import_findings("sarif", str(_FIX / "codeql-sqli.sarif"))
    assert "findings_imported" in client.get_remediation_metrics()


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "remediation.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    for method in ("importFindings", "verifyFinding", "createRemediationPlan",
                   "getRemediationProof", "getRemediationMetrics"):
        assert method in text
