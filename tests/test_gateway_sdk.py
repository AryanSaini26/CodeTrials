# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 28: Gateway SDKs."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.gateway.api import create_gateway_api

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))


def test_sdk_surface(tmp_path: Path) -> None:
    from codetrials_gateway import GatewayClient

    assert hasattr(GatewayClient, "register_gateway_agent")
    assert hasattr(GatewayClient, "verify_gateway_proof")
    assert hasattr(GatewayClient, "evaluate_gateway_call")
    client = TestClient(create_gateway_api(tmp_path))
    assert client.get("/api/gateway/v1/health").json()["status"] == "ok"
