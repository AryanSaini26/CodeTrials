"""Independent reference implementation for a clean summary counter."""

from typing import Any


def observe(inputs: dict[str, Any]) -> dict[str, int]:
    accepted = sum(n >= 0 for n in inputs["values"])
    return {"count": accepted, "buckets": accepted}
