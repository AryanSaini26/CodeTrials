"""Portable verdict rules. Also copied verbatim into the standalone pytest export."""

from __future__ import annotations

import json
from typing import Any, cast


def same(left: object, right: object) -> bool:
    # Python considers True == 1. Tool contracts distinguish those JSON values.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def mismatches(request: dict[str, Any], review: bool, trace: dict[str, Any] | None) -> list[str]:
    """Compare against caller-owned intent, never against the other adapter."""
    if trace is None or type(trace.get("admitted")) is not bool:
        raise ValueError("Missing schema decision")
    errors: list[str] = []
    if request.get("admitted", True) != trace["admitted"]:
        errors.append("schema")
    if not trace["admitted"]:
        if set(trace) != {"admitted"}:
            raise ValueError("Rejected at schema but trace contains later events")
        return errors
    stages = ("approved", "restored") if review else ()
    if set(trace) != {"admitted", "calls", "outcome", *stages}:
        raise ValueError("Unexpected trace fields")
    expected = request["arguments"]
    for stage in stages:
        if not isinstance(trace[stage], dict):
            raise ValueError("Missing review arguments")
        if not same(trace[stage], expected):
            errors.append(stage)
    if not isinstance(trace["calls"], list):
        raise ValueError("Missing invocation evidence")
    calls = cast(list[object], trace["calls"])
    if any(not isinstance(item, dict) for item in calls):
        raise ValueError("Missing invocation evidence")
    if len(calls) != int(request.get("admitted", True)):
        errors.append("call_count")
    elif calls and not same(calls[0], expected):
        errors.append("arguments")
    if not same(trace["outcome"], request["expect"]):
        errors.append("outcome")
    return errors
