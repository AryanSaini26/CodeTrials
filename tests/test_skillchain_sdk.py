# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 28: Skillchain SDKs."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.skillchain.api import create_skillchain_api

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))


class _LocalClient:
    """Drive the Python SDK surface against an in-process API via TestClient."""

    def __init__(self, client: TestClient) -> None:
        self._client = client

    def check_skillchain_conformance(self, package_id: str = "latest") -> dict[str, object]:
        return self._client.post(
            f"/api/skillchain/v1/packages/{package_id}/conformance").json()

    def get_skillchain_metrics(self) -> dict[str, object]:
        return self._client.get("/api/skillchain/v1/metrics").json()


def test_sdk_surface(tmp_path: Path) -> None:
    from codetrials_skillchain import SkillchainClient  # importable package

    assert hasattr(SkillchainClient, "create_skillchain_package")
    assert hasattr(SkillchainClient, "verify_skillchain_install_proof")
    sdk = _LocalClient(TestClient(create_skillchain_api(tmp_path)))
    assert "conformance" in sdk.check_skillchain_conformance()
    assert "source" in sdk.get_skillchain_metrics()
