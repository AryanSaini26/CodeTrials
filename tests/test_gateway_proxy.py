# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 14: fixture MCP proxy."""

from __future__ import annotations

import pytest

from codetrials.gateway.proxy import ProxyError, proxy_evaluate, start_proxy, stop_proxy
from tests.gateway_fixtures import SAFE_CALL, SECRET_CALL


def test_start_and_evaluate() -> None:
    state = start_proxy(mode="fixture")
    assert state.status == "running"
    assert proxy_evaluate(SAFE_CALL)["proxy_mode"] == "fixture"
    blocked = proxy_evaluate(SECRET_CALL)
    assert str(blocked["decision"]["decision"]).startswith("gateway_")


def test_stop_requires_confirm() -> None:
    state = start_proxy(mode="fixture")
    with pytest.raises(ProxyError):
        stop_proxy(state, confirm=False)
    assert stop_proxy(state, confirm=True).status == "stopped"


def test_real_mode_unsupported() -> None:
    with pytest.raises(ProxyError):
        start_proxy(mode="real")
