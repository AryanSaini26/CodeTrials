"""Corrected, local timer model. Feed both counters from the same set."""

from typing import Any


def observe(inputs: dict[str, Any]) -> dict[str, int]:
    values: list[int] = inputs["values"]
    accepted = [value for value in values if value >= 0]
    return {"count": len(accepted), "buckets": len(accepted)}
