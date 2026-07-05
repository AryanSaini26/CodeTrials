"""Quarantine and kill switch (Phase 16).

Quarantines unsafe tools/servers and kills risky agent sessions/agents. All actions are
confirm-gated and produce a public-safe event with a reason code and a decision. Quarantined tools
and killed agents are blocked from future calls (the policy engine reads their state).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from codetrials.gateway.common import hash_obj, make_id


class EnforcementError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class QuarantineEvent:
    quarantine_id: str
    subject_type: str  # tool | server
    subject_hash: str
    reason_code: str
    decision: str
    status: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "quarantine_id": self.quarantine_id,
            "subject_type": self.subject_type,
            "subject_hash": self.subject_hash,
            "reason_code": self.reason_code,
            "decision": self.decision,
            "status": self.status,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class KillEvent:
    kill_id: str
    subject_type: str  # session | agent
    subject_hash: str
    reason_code: str
    decision: str
    status: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kill_id": self.kill_id,
            "subject_type": self.subject_type,
            "subject_hash": self.subject_hash,
            "reason_code": self.reason_code,
            "decision": self.decision,
            "status": self.status,
            "created_at": self.created_at,
        }


_REASON_FOR: dict[str, str] = {
    "suspicious-tool": "GATEWAY_MCP_TOOL_POISONING_RISK",
    "suspicious-network-exfiltration": "GATEWAY_SECRET_TO_NETWORK_BLOCKED",
    "unauthenticated-mcp": "GATEWAY_TOOL_UNATTESTED",
    "tool-poisoning": "GATEWAY_MCP_TOOL_POISONING_RISK",
    "policy-violation": "GATEWAY_KILL_SWITCH_TRIGGERED",
    "compromised-agent": "GATEWAY_KILL_SWITCH_TRIGGERED",
    "credential-scope-exceeded": "GATEWAY_CREDENTIAL_SCOPE_EXCEEDED",
}


def quarantine_tool(
    subject_id: str, *, subject_type: str = "tool", reason: str = "suspicious-tool",
    confirm: bool = False,
) -> QuarantineEvent:
    if not confirm:
        raise EnforcementError("quarantine requires --confirm")
    return QuarantineEvent(
        quarantine_id=make_id("ctquar", [subject_id, reason]),
        subject_type=subject_type,
        subject_hash=hash_obj({"subject": subject_id}),
        reason_code=_REASON_FOR.get(reason, "GATEWAY_MCP_TOOL_POISONING_RISK"),
        decision="gateway_quarantine_tool", status="tool_quarantined",
        created_at=datetime.now(UTC).isoformat())


def kill_session(
    subject_id: str, *, subject_type: str = "session", reason: str = "policy-violation",
    confirm: bool = False,
) -> KillEvent:
    if not confirm:
        raise EnforcementError("kill requires --confirm")
    status = "agent_killed" if subject_type == "agent" else "session_killed"
    return KillEvent(
        kill_id=make_id("ctkill", [subject_id, reason]),
        subject_type=subject_type,
        subject_hash=hash_obj({"subject": subject_id}),
        reason_code=_REASON_FOR.get(reason, "GATEWAY_KILL_SWITCH_TRIGGERED"),
        decision="gateway_kill_session", status=status,
        created_at=datetime.now(UTC).isoformat())


def quarantine_from_dict(raw: dict[str, object]) -> QuarantineEvent:
    return QuarantineEvent(
        quarantine_id=str(raw.get("quarantine_id", "")),
        subject_type=str(raw.get("subject_type", "tool")),
        subject_hash=str(raw.get("subject_hash", "")),
        reason_code=str(raw.get("reason_code", "")),
        decision=str(raw.get("decision", "gateway_quarantine_tool")),
        status=str(raw.get("status", "tool_quarantined")),
        created_at=str(raw.get("created_at", "")),
    )


def kill_from_dict(raw: dict[str, object]) -> KillEvent:
    return KillEvent(
        kill_id=str(raw.get("kill_id", "")),
        subject_type=str(raw.get("subject_type", "session")),
        subject_hash=str(raw.get("subject_hash", "")),
        reason_code=str(raw.get("reason_code", "")),
        decision=str(raw.get("decision", "gateway_kill_session")),
        status=str(raw.get("status", "session_killed")),
        created_at=str(raw.get("created_at", "")),
    )
