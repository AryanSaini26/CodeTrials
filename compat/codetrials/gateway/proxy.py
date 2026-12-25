"""MCP proxy fixture mode (Phase 14).

A fixture-first MCP/tool proxy: it normalizes an MCP-style call, applies DLP labels, the policy
engine, and data-flow rules, and emits a gateway decision — with no real network required. Real
proxy mode would be confirm-gated and is intentionally not implemented. Public-safe outputs only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from codetrials.gateway.call import normalize_call
from codetrials.gateway.policy import default_policy, evaluate_call


class ProxyError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProxyState:
    proxy_id: str
    mode: str
    status: str  # running | stopped
    started_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "proxy_id": self.proxy_id,
            "mode": self.mode,
            "status": self.status,
            "started_at": self.started_at,
        }


def start_proxy(*, mode: str = "fixture", confirm: bool = False) -> ProxyState:
    if mode != "fixture" and not confirm:
        raise ProxyError("non-fixture proxy mode requires --confirm")
    if mode != "fixture":
        raise ProxyError("only fixture proxy mode is supported in v2.2")
    from codetrials.gateway.common import make_id

    return ProxyState(
        proxy_id=make_id("ctproxy", ["fixture"]), mode="fixture", status="running",
        started_at=datetime.now(UTC).isoformat())


def stop_proxy(state: ProxyState, *, confirm: bool = False) -> ProxyState:
    if not confirm:
        raise ProxyError("stopping the proxy requires --confirm")
    from dataclasses import replace

    return replace(state, status="stopped")


def proxy_evaluate(fixture: dict[str, object], *, policy: dict[str, object] | None = None) -> dict[
        str, object]:
    call = normalize_call(fixture)
    decision = evaluate_call(call, policy=policy or default_policy())
    return {
        "call": call.to_dict(),
        "decision": decision.to_dict(),
        "proxy_mode": "fixture",
    }


def proxy_state_from_dict(raw: dict[str, object]) -> ProxyState:
    return ProxyState(
        proxy_id=str(raw.get("proxy_id", "")),
        mode=str(raw.get("mode", "fixture")),
        status=str(raw.get("status", "stopped")),
        started_at=str(raw.get("started_at", "")),
    )


def explain_proxy(state: ProxyState) -> str:
    return f"Proxy {state.proxy_id} ({state.mode}): {state.status}."
