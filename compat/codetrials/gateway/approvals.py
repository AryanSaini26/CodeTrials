"""Approval workflow (Phase 15).

Generates approval requests for sensitive gateway decisions and records approve/deny outcomes.
Approve and deny are confirm-gated. Public-safe: agent/tool refs, permission categories, risk
buckets, reason codes, evidence hashes, and a status.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import cast

from codetrials.gateway.call import CallDecision
from codetrials.gateway.common import make_id


class ApprovalError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ApprovalRequest:
    approval_id: str
    agent_ref: str
    tool_ref: str
    permission_category: str
    risk_bucket: str
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]
    status: str  # pending | approved | denied | expired

    def to_dict(self) -> dict[str, object]:
        return {
            "approval_id": self.approval_id,
            "agent_ref": self.agent_ref,
            "tool_ref": self.tool_ref,
            "permission_category": self.permission_category,
            "risk_bucket": self.risk_bucket,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
            "status": self.status,
        }


def create_approval(
    decision: CallDecision, *, agent_ref: str = "", tool_ref: str = "",
    evidence_hashes: tuple[str, ...] = (),
) -> ApprovalRequest:
    return ApprovalRequest(
        approval_id=make_id("ctgwapp", [decision.call_id, decision.permission_category]),
        agent_ref=agent_ref, tool_ref=tool_ref,
        permission_category=decision.permission_category,
        risk_bucket=decision.risk_bucket,
        reason_codes=decision.reason_codes,
        evidence_hashes=evidence_hashes,
        status="pending")


def approve(request: ApprovalRequest, *, confirm: bool = False) -> ApprovalRequest:
    if not confirm:
        raise ApprovalError("approve requires --confirm")
    return replace(request, status="approved")


def deny(request: ApprovalRequest, *, confirm: bool = False) -> ApprovalRequest:
    if not confirm:
        raise ApprovalError("deny requires --confirm")
    return replace(request, status="denied")


def approval_from_dict(raw: dict[str, object]) -> ApprovalRequest:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return ApprovalRequest(
        approval_id=str(raw.get("approval_id", "")),
        agent_ref=str(raw.get("agent_ref", "")),
        tool_ref=str(raw.get("tool_ref", "")),
        permission_category=str(raw.get("permission_category", "unknown")),
        risk_bucket=str(raw.get("risk_bucket", "unknown")),
        reason_codes=_tup("reason_codes"),
        evidence_hashes=_tup("evidence_hashes"),
        status=str(raw.get("status", "pending")),
    )


def explain_approval(request: ApprovalRequest) -> str:
    return (
        f"Approval {request.approval_id} ({request.permission_category}, risk "
        f"{request.risk_bucket}): {request.status}."
    )
