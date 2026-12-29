"""Regenerate the directional matrix from 210 isolated Python SDK sessions."""

import importlib.metadata as metadata
import itertools
import json

import anyio
from probe import SCENARIOS, case, payloads, schemas

versions = {k: {"schema": s, "reply": payloads[k]} for k, s in schemas.items()}
versions.update(
    closed=dict(schema={**schemas["stable"], "additionalProperties": False}, reply={"id": 41}),
    omitted=dict(schema=schemas["optional"], reply={"id": 41}),
    enum=dict(
        schema={
            **schemas["required"],
            "properties": {
                "id": {"type": "integer"},
                "status": {"type": "string", "enum": ["done"]},
            },
        },
        reply={"id": 41, "status": "done"},
    ),
)


async def run():
    if metadata.version("mcp") != "1.30.0":
        raise ValueError("Use the pinned Python SDK")
    rows = {}
    for left, right in itertools.permutations(versions, 2):
        pair = {"stable": versions[left], "custom": versions[right]}
        for scenario in SCENARIOS:
            with anyio.fail_after(15):
                res = await case(
                    scenario,
                    "custom",
                    {k: v["schema"] for k, v in pair.items()},
                    {k: v["reply"] for k, v in pair.items()},
                )
            if res["protocol"] != "2025-11-25":
                raise ValueError("Unexpected negotiated protocol")
            if scenario == "pending_refresh":
                if res["outcome"] != ("accepted" if res["old_accepted_by_new"] else "rejected"):
                    raise ValueError("Measured result differs from schema cross-check")
                rows.setdefault(left, {})[right] = res["outcome"] == "accepted"
            elif res["outcome"] != "accepted":
                raise ValueError("A control failed")
    if sum(not v for row in rows.values() for v in row.values()) != 23:
        raise ValueError("Unexpected rejection count")
    print(
        "window.releasePairs = "
        + json.dumps(dict(versions=versions, accepted=rows), separators=(",", ":"))
        + ";"
    )


if __name__ == "__main__":
    anyio.run(run)
