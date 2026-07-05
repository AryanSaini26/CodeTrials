"""GitHub AI-agent activity detector (v2.3).

Classifies normalized GitHub events as agent-driven or human-driven using only public-safe
signals already present in the normalized records: actor/author type (bot vs user), AI/agent
label categories, and CodeTrials check-run markers. Honest about ambiguity: emits ``known`` /
``ambiguous`` / ``unknown`` / ``none`` per event and never inspects or stores raw PR/issue text.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.common import make_id

# Detection signal buckets.
AGENT_SIGNALS: tuple[str, ...] = ("known", "ambiguous", "unknown", "none")


def _pr_signal(event: dict[str, object]) -> str:
    author_type = str(event.get("author_type", event.get("actor_type", "unknown")))
    labels = cast("list[object]", event.get("label_categories", []))
    ai_label = "ai_generated" in [str(x) for x in labels]
    if author_type == "bot" and ai_label:
        return "known"
    if author_type == "bot" or ai_label:
        # bot without an AI label, or an AI label on a human-authored PR (conflicting signal)
        return "ambiguous"
    if author_type == "unknown":
        return "unknown"
    return "none"


def _event_signal(event: dict[str, object]) -> str:
    event_type = str(event.get("event_type", "unknown"))
    if event_type == "pull_request":
        return _pr_signal(event)
    if event_type in {"check_run", "check_suite"}:
        return "known" if event.get("check_name_bucket") == "codetrials" else "none"
    # Other event types: use actor type as a weak signal.
    actor_type = str(event.get("actor_type", "unknown"))
    if actor_type == "bot":
        return "ambiguous"
    if actor_type == "unknown":
        return "unknown"
    return "none"


def detect_agents(normalized: dict[str, object]) -> dict[str, object]:
    """Detect AI-agent activity across normalized GitHub events. Public-safe output."""
    events = cast("list[object]", normalized.get("events", []))
    records = [cast("dict[str, object]", e) for e in events if isinstance(e, dict)]
    signal_counts: dict[str, int] = {signal: 0 for signal in AGENT_SIGNALS}
    activity: list[dict[str, object]] = []
    identities: set[str] = set()
    for event in records:
        signal = _event_signal(event)
        signal_counts[signal] += 1
        actor_hash = str(event.get("author_hash", event.get("actor_hash", "")))
        if signal in {"known", "ambiguous"} and actor_hash:
            identities.add(actor_hash)
        activity.append({
            "event_type": event.get("event_type", "unknown"),
            "action": event.get("action", ""),
            "agent_signal": signal,
            "actor_type": event.get("actor_type", "unknown"),
            "identity_hash": actor_hash,
        })
    return {
        "detection_id": make_id("ctghdet", [sorted(signal_counts.items()), len(records)]),
        "event_count": len(records),
        "signal_counts": signal_counts,
        "distinct_agent_identities": len(identities),
        "activity": activity,
    }


def explain_detection(detection: dict[str, object]) -> str:
    """Return a plain-English, public-safe explanation of the detection result."""
    counts = cast("dict[str, object]", detection.get("signal_counts", {}))
    total = detection.get("event_count", 0)
    known = counts.get("known", 0)
    ambiguous = counts.get("ambiguous", 0)
    unknown = counts.get("unknown", 0)
    identities = detection.get("distinct_agent_identities", 0)
    return (
        f"Across {total} events: {known} clearly agent-driven, {ambiguous} ambiguous, "
        f"{unknown} of unknown provenance. {identities} distinct agent identities (hashed). "
        "Ambiguous and unknown activity is reported honestly rather than assumed to be either "
        "human or agent."
    )
