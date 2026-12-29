"""Check generated replies against the same seven releases as directions.py."""

import importlib.metadata as metadata
import itertools
import json

import anyio
from directions import versions
from probe import SCENARIOS, case

from codetrials.release.planner import plan


async def run():
    if metadata.version("mcp") != "1.30.0":
        raise ValueError("Use the pinned Python SDK")
    sessions = rejected = shared = controls = 0
    for left, right in itertools.permutations(versions, 2):
        a, b = versions[left]["schema"], versions[right]["schema"]
        schemas = {"stable": a, "custom": b}
        result = plan(a, b)
        pair = result.fixture(a, b)
        payloads = {"stable": pair["old"]["reply"], "custom": pair["new"]["reply"]}
        for scenario in SCENARIOS:
            with anyio.fail_after(15):
                res = await case(scenario, "custom", schemas, payloads)
            sessions += 1
            fails = scenario == "pending_refresh" and result.upgrade is not None
            if res["protocol"] != "2025-11-25" or res["outcome"] != (
                "rejected" if fails else "accepted"
            ):
                raise ValueError(f"Unexpected outcome for {left} -> {right} during {scenario}")
            rejected += int(fails)
            controls += int(scenario != "pending_refresh")
        if result.shared is not None:
            common = {"stable": result.shared, "custom": result.shared}
            with anyio.fail_after(15):
                res = await case("pending_refresh", "custom", schemas, common)
            sessions += 1
            if res["protocol"] != "2025-11-25" or res["outcome"] != "accepted":
                raise ValueError(f"Unexpected shared outcome for {left} -> {right}")
            shared += 1
    if (sessions, rejected, controls, shared) != (246, 28, 168, 36):
        raise ValueError("Unexpected matrix counts")
    print(json.dumps(dict(sessions=sessions, rejected=rejected, controls=controls, shared=shared)))


if __name__ == "__main__":
    anyio.run(run)
