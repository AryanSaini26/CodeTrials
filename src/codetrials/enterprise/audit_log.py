"""Enterprise append-only audit log (v2.3).

Builds a hash-chained, append-only audit log (JSONL) from enterprise activity. Each event carries an
``event_hash`` over its content and a ``prev_hash`` linking to the previous event, so any tamper,
reorder, or deletion is detectable. Public-safe: audit-event categories, hashes, decisions, and
reason codes only — never actor names, repo names, raw event bodies, or secrets.
"""

from __future__ import annotations

import json
from typing import cast

from codetrials.enterprise.common import canonical, find_forbidden_keys, make_id, sha
from codetrials.enterprise.reasons import AUDIT_EVENT_CATEGORIES

_CONTENT_FIELDS: tuple[str, ...] = (
    "event_id", "event_type", "timestamp", "actor_hash", "target_hash",
    "decision", "reason_codes", "evidence_hash", "prev_hash",
)


def _content(event: dict[str, object]) -> dict[str, object]:
    return {key: event.get(key, "") for key in _CONTENT_FIELDS}


def _event_hash(event: dict[str, object]) -> str:
    return sha(canonical(_content(event)))


def make_event(
    event_type: str, *, actor_hash: str = "", target_hash: str = "", decision: str = "",
    reason_codes: list[str] | None = None, evidence_hash: str = "", timestamp: str = "",
) -> dict[str, object]:
    """Build an unlinked audit event (prev_hash/event_hash assigned when chained)."""
    category = event_type if event_type in AUDIT_EVENT_CATEGORIES else "policy_evaluated"
    return {
        "event_id": make_id("ctaudit", [category, actor_hash, target_hash, decision, timestamp]),
        "event_type": category,
        "timestamp": timestamp,
        "actor_hash": actor_hash,
        "target_hash": target_hash,
        "decision": decision,
        "reason_codes": list(reason_codes or []),
        "evidence_hash": evidence_hash,
    }


def build_chain(events: list[dict[str, object]]) -> list[dict[str, object]]:
    """Link events into a hash chain, assigning prev_hash and event_hash to each."""
    chained: list[dict[str, object]] = []
    prev_hash = ""
    for raw in events:
        event = dict(raw)
        event["prev_hash"] = prev_hash
        event["event_hash"] = _event_hash(event)
        chained.append(event)
        prev_hash = str(event["event_hash"])
    return chained


def render_jsonl(events: list[dict[str, object]]) -> str:
    return "".join(json.dumps(event, sort_keys=True) + "\n" for event in events)


def parse_jsonl(text: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for line in text.splitlines():
        if line.strip():
            events.append(cast("dict[str, object]", json.loads(line)))
    return events


def verify_chain(events: list[dict[str, object]]) -> dict[str, object]:
    """Verify the hash chain. Returns validity plus the index of the first broken event."""
    prev_hash = ""
    for index, event in enumerate(events):
        recomputed = _event_hash(event)
        if recomputed != str(event.get("event_hash", "")):
            return {"valid": False, "broken_at": index, "reason": "event_hash_mismatch",
                    "event_count": len(events)}
        if str(event.get("prev_hash", "")) != prev_hash:
            return {"valid": False, "broken_at": index, "reason": "prev_hash_mismatch",
                    "event_count": len(events)}
        prev_hash = recomputed
    return {"valid": True, "broken_at": -1, "reason": "", "event_count": len(events),
            "head_hash": prev_hash}


def summarize(events: list[dict[str, object]]) -> dict[str, object]:
    """Summarize an audit log into public-safe category and decision tallies."""
    type_counts: dict[str, int] = {}
    decision_counts: dict[str, int] = {}
    for event in events:
        etype = str(event.get("event_type", "unknown"))
        type_counts[etype] = type_counts.get(etype, 0) + 1
        decision = str(event.get("decision", ""))
        if decision:
            decision_counts[decision] = decision_counts.get(decision, 0) + 1
    verification = verify_chain(events)
    return {
        "summary_id": make_id("ctauditsum", [sorted(type_counts.items())]),
        "event_count": len(events),
        "event_type_counts": type_counts,
        "decision_counts": decision_counts,
        "chain_valid": verification["valid"],
        "head_hash": verification.get("head_hash", ""),
    }


def head_hash(events: list[dict[str, object]]) -> str:
    return str(events[-1].get("event_hash", "")) if events else ""


def build_from_artifacts(artifacts: dict[str, object]) -> list[dict[str, object]]:
    """Build an audit chain from enterprise artifacts (config/inventory/policy/evaluation/proof)."""
    events: list[dict[str, object]] = []
    events.append(make_event("enterprise_initialized", timestamp="t0"))
    if "enterprise-inventory.json" in artifacts:
        inventory = cast("dict[str, object]", artifacts["enterprise-inventory.json"])
        events.append(make_event(
            "inventory_built", target_hash=str(inventory.get("inventory_id", "")),
            evidence_hash=sha(canonical(inventory)), timestamp="t1"))
    if "evaluation.json" in artifacts:
        evaluation = cast("dict[str, object]", artifacts["evaluation.json"])
        decision = str(evaluation.get("worst_decision", ""))
        reasons = [str(r) for r in cast("list[object]", evaluation.get("reason_codes", []))]
        category = "action_blocked" if "block" in decision else "policy_evaluated"
        events.append(make_event(
            category, target_hash=str(evaluation.get("evaluation_id", "")), decision=decision,
            reason_codes=reasons, evidence_hash=sha(canonical(evaluation)), timestamp="t2"))
    if "simulation.json" in artifacts:
        simulation = cast("dict[str, object]", artifacts["simulation.json"])
        events.append(make_event(
            "policy_evaluated", target_hash=str(simulation.get("simulation_id", "")),
            decision=str(simulation.get("expected_decision", "")),
            evidence_hash=sha(canonical(simulation)), timestamp="t3"))
    return build_chain(events)


def log_is_safe(events: list[dict[str, object]]) -> bool:
    return all(find_forbidden_keys(event) == [] for event in events)
