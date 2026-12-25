"""Gateway call model (Phase 11).

Normalizes a tool call (from a fixture) into a public-safe gateway call, and evaluates it into a
gateway decision by combining agent, tool, context, credential, and policy signals. Raw request and
response data are never emitted — only permission categories, data labels, hashes, and a decision.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.gateway.common import hash_obj, make_id, public_summary
from codetrials.gateway.reasons import DATA_LABELS, PERMISSION_CATEGORIES


@dataclass(frozen=True, slots=True)
class GatewayCall:
    call_id: str
    schema_version: str
    agent_ref: str
    tool_category: str
    context_ref: str
    permission_category: str
    input_label: str
    output_label: str
    credential_lease_hash: str
    request_hash: str
    response_hash: str
    request_summary: str
    timestamp: str

    def to_dict(self) -> dict[str, object]:
        return {
            "call_id": self.call_id,
            "schema_version": self.schema_version,
            "agent_ref": self.agent_ref,
            "tool_category": self.tool_category,
            "context_ref": self.context_ref,
            "permission_category": self.permission_category,
            "input_label": self.input_label,
            "output_label": self.output_label,
            "credential_lease_hash": self.credential_lease_hash,
            "request_hash": self.request_hash,
            "response_hash": self.response_hash,
            "request_summary": self.request_summary,
            "timestamp": self.timestamp,
        }


def normalize_call(fixture: dict[str, object]) -> GatewayCall:
    permission = str(fixture.get("permission_category", "unknown"))
    if permission not in PERMISSION_CATEGORIES:
        permission = "unknown"
    input_label = str(fixture.get("input_label", "unknown_sensitive"))
    output_label = str(fixture.get("output_label", "unknown_sensitive"))
    if input_label not in DATA_LABELS:
        input_label = "unknown_sensitive"
    if output_label not in DATA_LABELS:
        output_label = "unknown_sensitive"
    agent = str(fixture.get("agent", "unknown"))
    request_summary = public_summary(str(fixture.get("request_summary", "")))
    return GatewayCall(
        call_id=make_id("ctcall", [agent, permission, fixture.get("request_summary")]),
        schema_version="1.0",
        agent_ref=hash_obj({"agent": agent}),
        tool_category=str(fixture.get("tool_category", "unknown")),
        context_ref=str(fixture.get("context_ref", "")),
        permission_category=permission,
        input_label=input_label,
        output_label=output_label,
        credential_lease_hash=str(fixture.get("credential_lease_hash", "")),
        request_hash=hash_obj({"request": request_summary}),
        response_hash="",
        request_summary=request_summary,
        timestamp=datetime.now(UTC).isoformat(),
    )


def call_from_dict(raw: dict[str, object]) -> GatewayCall:
    return GatewayCall(
        call_id=str(raw.get("call_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        agent_ref=str(raw.get("agent_ref", "")),
        tool_category=str(raw.get("tool_category", "unknown")),
        context_ref=str(raw.get("context_ref", "")),
        permission_category=str(raw.get("permission_category", "unknown")),
        input_label=str(raw.get("input_label", "unknown_sensitive")),
        output_label=str(raw.get("output_label", "unknown_sensitive")),
        credential_lease_hash=str(raw.get("credential_lease_hash", "")),
        request_hash=str(raw.get("request_hash", "")),
        response_hash=str(raw.get("response_hash", "")),
        request_summary=str(raw.get("request_summary", "")),
        timestamp=str(raw.get("timestamp", "")),
    )


@dataclass(frozen=True, slots=True)
class CallDecision:
    call_id: str
    decision: str
    reason_codes: tuple[str, ...]
    permission_category: str
    input_label: str
    risk_bucket: str

    def to_dict(self) -> dict[str, object]:
        return {
            "call_id": self.call_id,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
            "permission_category": self.permission_category,
            "input_label": self.input_label,
            "risk_bucket": self.risk_bucket,
        }


def call_decision_from_dict(raw: dict[str, object]) -> CallDecision:
    return CallDecision(
        call_id=str(raw.get("call_id", "")),
        decision=str(raw.get("decision", "gateway_block")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
        permission_category=str(raw.get("permission_category", "unknown")),
        input_label=str(raw.get("input_label", "unknown_sensitive")),
        risk_bucket=str(raw.get("risk_bucket", "unknown")),
    )


def explain_call_decision(decision: CallDecision) -> str:
    return (
        f"Call {decision.call_id}: {decision.decision} ({decision.permission_category}, "
        f"input {decision.input_label}); reasons {', '.join(decision.reason_codes) or 'none'}."
    )
