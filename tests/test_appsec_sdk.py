# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false
"""Tests for the AppSec twin + Validation Lab SDKs (Phase 29)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.appsec_twin.api import create_appsec_api

_SDK_PATH = Path(__file__).resolve().parents[1] / "sdk" / "python"
if str(_SDK_PATH) not in sys.path:
    sys.path.insert(0, str(_SDK_PATH))

from codetrials_appsec import AppSecClient  # noqa: E402

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec" / "fastapi-app"


class _Backed(AppSecClient):
    def __init__(self, client: TestClient) -> None:
        super().__init__(base_url="http://testserver")
        self._client = client

    def _get(self, path: str) -> object:  # type: ignore[override]
        return self._client.get(path).json()

    def _post(self, path: str, payload: dict[str, object] | None = None) -> object:  # type: ignore[override]
        return self._client.post(path, json=payload or {}).json()


def _sdk(tmp_path: Path) -> _Backed:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    shutil.copytree(_FIX, tmp_path / "app")
    return _Backed(TestClient(create_appsec_api(tmp_path)))


def test_full_sdk_flow(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    twin = client.create_twin()
    client.discover(str(twin["twin_id"]))
    campaign = client.create_campaign("idor")
    run = client.run_campaign(str(campaign["campaign_id"]))
    rid = str(run["run_id"])
    assert client.get_exploit_graph(rid)["nodes"]
    assert client.verify_proof(rid)["verified"] is True


def test_metrics(tmp_path: Path) -> None:
    client = _sdk(tmp_path)
    client.create_twin()
    client.discover("x")
    assert "routes_discovered" in client.get_metrics()


def test_typescript_sdk_exists() -> None:
    ts = Path(__file__).resolve().parents[1] / "sdk" / "typescript" / "src" / "appsec.ts"
    assert ts.is_file()
    text = ts.read_text(encoding="utf-8")
    for method in ("createTwin", "discover", "createCampaign", "runCampaign",
                   "getExploitGraph", "verifyProof", "getMetrics"):
        assert method in text
    index = ts.parent / "index.ts"
    assert "./appsec.js" in index.read_text(encoding="utf-8")
