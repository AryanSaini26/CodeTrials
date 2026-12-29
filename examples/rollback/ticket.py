"""Synthetic fixed-output handoff, no model, network, or real side effect."""

import json


def finish(state):
    acknowledgements = []
    if state.get("team") == "billing" and state.get("pending") == "approve-7":
        acknowledgements.append(state["pending"])
    return {
        "team": state.get("team"),
        "request": state.get("pending"),
        "acknowledgements": len(acknowledgements),
    }


def prepare(seed):
    # The caller checks the expected in-memory decision again after restoration.
    if finish(seed) != dict(team="billing", request="approve-7", acknowledgements=1):
        return None
    return json.loads(json.dumps(seed))


def observe(saved):
    return finish(saved)
