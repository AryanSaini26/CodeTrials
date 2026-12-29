"""Tiny offline state machine. Synthetic job IDs, no persistence or network."""

from typing import Any


def replay(inputs: dict[str, Any], *, disconnect: bool, fixed: bool = False) -> dict[str, int]:
    # Complete the job on the server. The old tab has an incomplete copy.
    jobs = {"job": "result"}
    stored = {"answer": "job"}
    screen: dict[str, str] = {}
    if disconnect and not fixed and inputs["client"] != "new" and inputs["timing"] == "late":
        # Simulate a stale client replacing the answer or inserting another one.
        key = "answer" if inputs["id"] == "same" else "draft"
        stored[key] = "partial"
    else:
        screen.update(stored)
    next_request = len(stored)
    # Two callbacks for a single logical job must not create two deliveries.
    for _ in range(2):
        for key, job in stored.items():
            if job in jobs:
                screen[key] = jobs[job]
    return {
        "jobs": len(jobs),
        "visible": sum(value == "result" for value in screen.values()),
        "stored": sum(value in jobs for value in stored.values()),
        "next": next_request,
    }
