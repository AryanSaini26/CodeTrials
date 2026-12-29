"""Intentionally incomplete fix. The permissive registry exposes the mismatch."""

from typing import Any


def observe(inputs: dict[str, Any]) -> dict[str, int]:
    values: list[int] = inputs["values"]
    accepted = [value for value in values if value >= 0]
    registry = accepted if inputs["registry"] == "filtered" else values
    return {"count": len(registry), "buckets": len(accepted)}
