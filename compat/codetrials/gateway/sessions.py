"""Session and trace integration (Phase 17).

Ingests gateway sessions from fixtures and links them to AgentOps/WorkGraph traces. Gateway
decisions are summarized as buckets in the session; raw trace data is never emitted. Public-safe:
session hash, decision buckets, and link hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import hash_obj, make_id


@dataclass(frozen=True, slots=True)
class GatewaySession:
    session_id: str
    session_hash: str
    agent_ref: str
    risk_bucket: str
    decision_buckets: dict[str, int]
    event_count: int

    def to_dict(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "session_hash": self.session_hash,
            "agent_ref": self.agent_ref,
            "risk_bucket": self.risk_bucket,
            "decision_buckets": dict(self.decision_buckets),
            "event_count": self.event_count,
        }


def ingest_session(fixture: dict[str, object]) -> GatewaySession:
    events = cast("list[object]", fixture.get("events", []))
    buckets: dict[str, int] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        decision = str(cast("dict[str, object]", event).get(
            "decision", cast("dict[str, object]", event).get("decision_bucket", "unknown")))
        buckets[decision] = buckets.get(decision, 0) + 1
    session_id = str(fixture.get("session_id", "session"))
    return GatewaySession(
        session_id=session_id,
        session_hash=hash_obj({"session": session_id}),
        agent_ref=hash_obj({"agent": fixture.get("agent", "unknown")}),
        risk_bucket=str(fixture.get("risk_bucket", "unknown")),
        decision_buckets=buckets,
        event_count=len(events),
    )


@dataclass(frozen=True, slots=True)
class LinkedTrace:
    link_id: str
    session_hash: str
    agentops_trace_hash: str
    workgraph_node_hash: str
    gateway_decision_buckets: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "link_id": self.link_id,
            "session_hash": self.session_hash,
            "agentops_trace_hash": self.agentops_trace_hash,
            "workgraph_node_hash": self.workgraph_node_hash,
            "gateway_decision_buckets": dict(self.gateway_decision_buckets),
        }


def link_trace(
    session: GatewaySession, *, agentops_trace: dict[str, object] | None = None,
    workgraph_node: dict[str, object] | None = None,
) -> LinkedTrace:
    return LinkedTrace(
        link_id=make_id("ctlink", [session.session_id, "trace"]),
        session_hash=session.session_hash,
        agentops_trace_hash=hash_obj(agentops_trace) if agentops_trace else "",
        workgraph_node_hash=hash_obj(workgraph_node) if workgraph_node else "",
        gateway_decision_buckets=dict(session.decision_buckets),
    )


def session_from_dict(raw: dict[str, object]) -> GatewaySession:
    buckets_raw = raw.get("decision_buckets", {})
    buckets = {str(k): int(cast("int", v)) for k, v in cast(
        "dict[str, object]", buckets_raw).items()} if isinstance(buckets_raw, dict) else {}
    return GatewaySession(
        session_id=str(raw.get("session_id", "")),
        session_hash=str(raw.get("session_hash", "")),
        agent_ref=str(raw.get("agent_ref", "")),
        risk_bucket=str(raw.get("risk_bucket", "unknown")),
        decision_buckets=buckets,
        event_count=int(cast("int", raw.get("event_count", 0)) or 0),
    )


def explain_session(session: GatewaySession) -> str:
    return (
        f"Session {session.session_id}: {session.event_count} events, risk "
        f"{session.risk_bucket}; decisions {session.decision_buckets}."
    )
