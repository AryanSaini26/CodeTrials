"""Trusted synthetic client. A new fake service is created on each call."""

from typing import Any

type Data = dict[str, Any]


def send(event: Data, cancel: bool = False) -> Data:
    request = event["request"]
    answer = request["choice"]
    if cancel and event["route"] == "callback" and answer == "allow":
        answer = "cancel"
    limit = {"modern": 15, "hosted": 30}.get(event["route"], 7 * 24 * 60)
    expired = request["minute"] >= limit
    received = "blocked" if expired else answer
    attempts = 0
    outbox: set[str] = set()
    if received == "allow":
        # Two attempts share the same one-use decision key. Neither sends mail.
        for _ in range(2):
            attempts += 1
            outbox.add("one-fictional-draft")
    return {
        "adapter": answer,
        "gateway": "expired" if expired else answer,
        "receiver": received,
        "attempts": attempts,
        "writes": len(outbox),
        "report": {"blocked": "expired", "cancel": "cancelled", "allow": "sent", "deny": "denied"}[
            received
        ],
    }


def pause(event: Data) -> Data:
    # Pause just before the last group. Journal and saved state are separate.
    turns = event["route"].replace("+", "").split("/")
    outbox = list("".join(turns[:-1]))
    return {"journal": outbox, "saved": sorted(set(outbox)), "pending": list(turns[-1])}


def resume(event: Data, repeat: bool = False) -> Data:
    previous = event["checkpoint"]
    journal = list(previous["journal"])
    saved = set(previous["saved"])
    pending = list(previous["pending"])
    if event["request"]["rewind"]:
        pending.append("A")
    elif repeat and journal:
        # Fault injection for the companion example. Saved state can hide duplicates.
        pending.append(journal[0])
    for call in pending:
        journal.append(call)
        saved.add(call)
    return {
        "attempts": len(journal),
        "writes": "".join(sorted(journal)),
        "saved": "".join(sorted(saved)),
        "next": "ready" if len(saved) == event["request"]["calls"] else "failed",
    }


def capture(event: Data) -> Data:
    request = event["request"]
    match request["kind"]:
        case "approval":
            return send(event)
        case "resume":
            return resume({**event, "checkpoint": pause(event)})
        case "search":
            if request["omitted"]:
                return {"report": "partial"}
            return {"report": "results" if request["visible"] else "none-visible"}
        case "cleanup":
            old, replacement = object(), object()
            registry = {request["object"]: old}
            if event["route"] == "late":
                registry[request["object"]] = replacement
            if registry.get(request["object"]) is old:
                del registry[request["object"]]
            registry.setdefault(request["object"], replacement)
            owner = "replacement" if registry[request["object"]] is replacement else "old"
            return {"owner": owner, "active": len(registry)}
        case "metrics":
            packets = [(False, 2), (False, 3), (True, 7), (True, 8)]
            if event["route"] == "history-first":
                packets = packets[2:] + packets[:2]
            return {
                "ordinary": sum(value for historic, value in packets if not historic),
                "historical": "+".join(str(value) for historic, value in packets if historic),
            }
        case _:
            raise ValueError("Unknown case")
