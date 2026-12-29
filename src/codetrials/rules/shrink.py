"""Propose a smaller counterexample without silently expanding a reviewer's approval."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Iterator
from copy import deepcopy
from itertools import combinations
from typing import cast

from codetrials.rollback.protocol import Environment, Object, launch
from codetrials.rules.model import SIDES, mismatches, require, validate, verdict


def subsets(values: list[int]) -> Iterator[list[int]]:
    seen: set[tuple[int, ...]] = set()
    for size in range(1, len(values)):
        for batch in combinations(values, size):
            if batch not in seen:
                seen.add(batch)
                yield list(batch)


async def measure(
    report: Object, probe: Object, envs: dict[str, Environment], timeout: float
) -> Object:
    """Use a fresh pair of adapter processes for each input."""
    observed: Object = {"source": {}, "target": {}, "tested": {}}
    single: Object = {
        **report,
        "rule": {**report["rule"], "probes": [probe]},
        "observed": observed,
    }
    for side in SIDES:
        async with launch(side, envs[side], timeout) as worker:
            result = await worker.call("observe", probe["input"])
            if result is None:
                raise ValueError("Cannot minimize a missing observation")
            observed[side][probe["id"]] = result
            validate(single)
            require(
                probe["expected"].keys() <= result.keys(),
                "Cannot minimize an incomplete observation",
            )
    return single


async def minimize(
    report: Object, envs: dict[str, Environment], timeout: float, key: str, field: str
) -> tuple[Object, int]:
    validate(report)
    rule = report["rule"]
    require(bool(rule["reviewer"]), "Start from a reviewed rule")
    selected = [p for p in rule["probes"] if p["id"] == key and p["exception"] is None]
    require(bool(selected), "Select a non-exempt probe")
    base = selected[0]
    values = base["input"].get(field)
    require(type(values) is list and 2 <= len(values) <= 6, "Select a list of 2 to 6 integers")
    waived = {
        json.dumps(p["input"], sort_keys=True) for p in rule["probes"] if p["exception"] is not None
    }
    async with asyncio.timeout(60):
        original = await measure(report, base, envs, timeout)
        row = verdict(original, base)
        require(row["state"] == "behavior_gap", "Reproduce a behavior gap first")
        attempts = 0
        for batch in subsets(cast(list[int], values)):
            probe = deepcopy(base)
            probe["input"][field] = batch
            if json.dumps(probe["input"], sort_keys=True) in waived:
                continue
            attempts += 1
            result = await measure(report, probe, envs, timeout)
            reference = result["observed"]["source"][key]
            target = result["observed"]["target"][key]
            proposal = {k: reference[k] for k in base["expected"]}
            if sorted(mismatches(proposal, target)) == row["different"]:
                probe["expected"] = proposal
                result["rule"]["reviewer"] = None
                validate(result)
                return result, attempts
    raise ValueError("No shorter eligible nonempty subsequence preserved the differing fields")
