"""Enforcement gateways and bypass detection (Trials 035-039).

The exchange is only as strong as the point that enforces it. A gateway sits in front of a protected
surface — an MCP proxy, a GitHub app, a CI admission controller, or an internal-API sidecar — and
refuses to let an action through unless it carries a valid Short-Lived Action Permit bound to that
exact action. This module verifies presented permits at the enforcement point and detects *bypass*:
an action that reaches a protected surface with no permit, a permit for a different surface, or a
permit that does not match the gateway's own audience. CodeTrials is not a general API gateway or a
service mesh; it is the admission check such a gateway calls. Every path fails closed.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exchange.common import hash_obj, sign_canonical
from codetrials.exchange.permits import verify_permit
from codetrials.exchange.reasons import GATEWAY_MODES, PROTECTED_SURFACES

# Which protected surfaces each gateway mode is allowed to front.
_MODE_SURFACES: dict[str, frozenset[str]] = {
    "mcp_proxy": frozenset({"mcp"}),
    "github_app": frozenset({"github", "github_pr"}),
    "ci_admission": frozenset({"ci"}),
    "reverse_proxy": frozenset(PROTECTED_SURFACES),
    "sidecar": frozenset(PROTECTED_SURFACES),
    "sdk": frozenset(PROTECTED_SURFACES),
}


@dataclass(frozen=True, slots=True)
class GatewayAction:
    """A source-free description of an action reaching a protected surface."""

    capability_category: str
    protected_surface: str
    audience_hash: str

    def action_hash(self) -> str:
        return hash_obj({
            "capability_category": self.capability_category,
            "protected_surface": self.protected_surface,
            "audience_hash": self.audience_hash,
        })


@dataclass(frozen=True, slots=True)
class EnforcementResult:
    outcome: str  # allowed | blocked
    reason_codes: tuple[str, ...]
    bypass_detected: bool
    receipt: dict[str, object]

    @property
    def allowed(self) -> bool:
        return self.outcome == "allowed"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "outcome": self.outcome,
            "bypass_detected": self.bypass_detected,
            "reason_codes": list(self.reason_codes),
            "receipt": self.receipt,
        }


def enforce(
    mode: str,
    action: GatewayAction,
    permit: object,
    *,
    now: str = "2026-08-01T12:06:00Z",
    spent_cache: set[str] | None = None,
) -> EnforcementResult:
    """Enforce a permit at a gateway and detect bypass. Fails closed on anything unexpected."""
    # An unknown gateway mode or a surface the gateway may not front is itself a bypass attempt.
    if mode not in GATEWAY_MODES or action.protected_surface not in PROTECTED_SURFACES:
        return _blocked(mode, action, ("EXCHANGE_BYPASS_DETECTED",), bypass=True)
    if action.protected_surface not in _MODE_SURFACES.get(mode, frozenset()):
        return _blocked(mode, action, ("EXCHANGE_BYPASS_DETECTED",), bypass=True)

    # No permit presented at a protected surface is the canonical bypass.
    if permit is None:
        return _blocked(mode, action, ("EXCHANGE_BYPASS_DETECTED",), bypass=True)

    verification = verify_permit(
        permit, capability=action.capability_category, surface=action.protected_surface,
        audience_hash=action.audience_hash, now=now, spent_cache=spent_cache)
    if not verification.ok:
        # A mis-bound permit (wrong surface/audience/capability) is treated as a bypass attempt.
        bypass = verification.permit_status == "mismatch"
        codes = (*verification.reason_codes, *(("EXCHANGE_BYPASS_DETECTED",) if bypass else ()))
        return _blocked(mode, action, codes, bypass=bypass)

    return _allowed(mode, action)


def _allowed(mode: str, action: GatewayAction) -> EnforcementResult:
    codes = ("EXCHANGE_PERMIT_VALID",)
    return EnforcementResult(
        outcome="allowed", reason_codes=codes, bypass_detected=False,
        receipt=_receipt(mode, action, "allowed", codes, bypass=False))


def _blocked(
    mode: str, action: GatewayAction, codes: tuple[str, ...], *, bypass: bool,
) -> EnforcementResult:
    return EnforcementResult(
        outcome="blocked", reason_codes=codes, bypass_detected=bypass,
        receipt=_receipt(mode, action, "blocked", codes, bypass=bypass))


def _receipt(
    mode: str, action: GatewayAction, outcome: str, codes: tuple[str, ...], *, bypass: bool,
) -> dict[str, object]:
    receipt: dict[str, object] = {
        "schema_version": "1.0",
        "gateway_mode": mode,
        "action_hash": action.action_hash(),
        "capability_category": action.capability_category,
        "protected_surface": action.protected_surface,
        "outcome": outcome,
        "bypass_detected": bypass,
        "reason_codes": list(codes),
        "label": "local_demo",
        "privacy": "source-free enforcement receipt; hashes, buckets, and reason codes only",
    }
    receipt["signature"] = sign_canonical(receipt)
    return receipt
