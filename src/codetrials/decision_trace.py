"""Compare bounded, redacted client traces. No SDK or network access on the read path."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from copy import deepcopy
from itertools import product
from pathlib import Path
from typing import Any

from codetrials.rollback.protocol import Environment, Object, Unavailable, launch, parse, read

VERSION = "codetrials.trace.v1"
MAX_FILE = 32768
LIFETIMES = {"direct": 10080, "callback": 10080, "modern": 15, "hosted": 30}
ANSWERS = ("allow", "deny", "cancel", "expired", "unknown")
SIDES = ("baseline", "candidate")


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid decision trace")


def fields(obj: Any, *names: str) -> None:
    require(type(obj) is dict and set(obj) == set(names))


def number(value: Any, upper: int, lower: int = 0) -> None:
    require(type(value) is int and lower <= value <= upper)


def label(value: Any) -> None:
    require(
        type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value) is not None
    )


def schedules(calls: int, depends: str = "none", mode: str = "per-call") -> list[str]:
    """Enumerate ordered partitions. A slash separates turns, plus joins simultaneous calls."""
    number(calls, 3, 2)
    require(depends in ("none", "A>B") and mode in ("batch", "per-call"))
    names = "ABC"[:calls]
    if mode == "batch":
        require(depends == "none")
        return ["+".join(names)]
    orders: list[str] = []
    for turns in range(1, calls + 1):
        for slots in product(range(turns), repeat=calls):
            if len(set(slots)) != turns or (depends == "A>B" and slots[0] >= slots[1]):
                continue
            orders.append(
                "/".join(
                    "+".join(names[i] for i, turn in enumerate(slots) if turn == slot)
                    for slot in range(turns)
                )
            )
    return orders


def plan(calls: int, depends: str, mode: str) -> list[Object]:
    return [
        {
            "request": {
                "kind": "resume",
                "calls": calls,
                "depends": depends,
                "mode": mode,
                "rewind": False,
                "layout": layout,
                "store": store,
                "runtime": runtime,
            },
            "route": route,
        }
        for layout, store, runtime, route in product(
            ("root", "nested"),
            ("sync", "async", "exit"),
            ("python", "javascript"),
            schedules(calls, depends, mode),
        )
    ]


def expected(request: Object, route: str) -> Object:
    """Small reference contracts, deliberately independent of the captured results."""
    require(type(request) is dict and type(route) is str)
    kind = request.get("kind")
    if kind == "approval":
        fields(request, "kind", "choice", "minute")
        choice, minute = request["choice"], request["minute"]
        require(choice in ("allow", "deny") and route in LIFETIMES)
        number(minute, 20160)
        expired = minute >= LIFETIMES[route]
        answer = "expired" if expired else choice
        return {
            "adapter": choice,
            "gateway": answer,
            "receiver": "blocked" if expired else choice,
            "writes": int(answer == "allow"),
            "report": "expired" if expired else "sent" if choice == "allow" else "denied",
        }
    if kind == "resume":
        extra = ("migrate",) if "migrate" in request else ()
        fields(
            request,
            "kind",
            "calls",
            "depends",
            "mode",
            "rewind",
            "layout",
            "store",
            "runtime",
            *extra,
        )
        require(type(request.get("migrate", False)) is bool)
        require(
            request["layout"] in ("root", "nested")
            and request["store"] in ("sync", "async", "exit")
        )
        require(request["runtime"] in ("python", "javascript") and type(request["rewind"]) is bool)
        count = request["calls"]
        require(route in schedules(count, request["depends"], request["mode"]))
        return {
            "writes": ("A" if request["rewind"] else "") + "ABC"[:count],
            "saved": "ABC"[:count],
            "next": "ready",
        }
    if kind == "search":
        fields(request, "kind", "visible", "omitted")
        number(request["visible"], 1000000)
        number(request["omitted"], 1000000)
        require(route in ("direct", "callback"))
        return {
            "report": "partial"
            if request["omitted"]
            else "results"
            if request["visible"]
            else "none-visible"
        }
    if kind == "cleanup":
        fields(request, "kind", "object")
        require(request["object"] in ("partition", "meter", "scope"))
        require(route in ("early", "late"))
        return {"owner": "replacement", "active": 1}
    fields(request, "kind")
    require(kind == "metrics" and route in ("current-first", "history-first"))
    return {"ordinary": 5, "historical": "7+8"}


def inspect_run(request: Object, run: Object) -> Object:
    fields(run, "release", "route", "observed")
    label(run["release"])
    target = expected(request, run["route"])
    kind, obs = request["kind"], run["observed"]
    if kind in ("approval", "resume"):
        fields(obs, *target, "attempts")
        number(obs["attempts"], 10000)
    else:
        fields(obs, *target)
    if kind == "approval":
        require(obs["adapter"] in ANSWERS and obs["gateway"] in ANSWERS)
        require(obs["receiver"] in (*ANSWERS, "blocked"))
        require(obs["report"] in ("sent", "denied", "cancelled", "expired", "unknown", "pending"))
        if obs["writes"] is not None:
            number(obs["writes"], obs["attempts"])
    elif kind == "resume":
        require(obs["next"] in ("ready", "failed", "pending", "unknown"))
        for key in ("writes", "saved"):
            value = obs[key]
            if value is not None:
                require(
                    type(value) is str
                    and len(value) <= 32
                    and set(value) <= set("ABC"[: request["calls"]])
                )
                require(value == "".join(sorted(value)))
                if key == "writes":
                    require(len(value) <= obs["attempts"])
    elif kind == "search":
        require(obs["report"] in ("partial", "results", "none-visible", "empty", "unknown"))
    elif kind == "cleanup":
        require(obs["owner"] in ("old", "replacement", "missing", "unknown"))
        number(obs["active"], 10000)
    else:
        number(obs["ordinary"], 10000)
        require(obs["historical"] in ("7+8", "7", "8", "15", "missing", "unknown"))
    unknown = [key for key in target if obs[key] in ("unknown", None)]
    differences = [key for key in target if key not in unknown and obs[key] != target[key]]
    return {"expected": target, "differences": differences, "unknown": unknown}


def origin_status(origin: Object, release: str) -> str:
    fields(origin, "schema", "release", "attempt", "verdict", "matched", "mismatched", "unknown")
    require(origin["schema"] == "stratum.origin.v1" and origin["release"] == release)
    number(origin["attempt"], 1000000, 1)
    counts = [origin[name] for name in ("matched", "mismatched", "unknown")]
    for n in counts:
        number(n, 10000)
    number(sum(counts), 10000, 1)
    result = "mismatch" if origin["mismatched"] else "unknown" if origin["unknown"] else "match"
    require(result == origin["verdict"])
    return result


def check(trace: Object, origin: Object | None = None) -> Object:
    fields(trace, "schema", "request", *SIDES)
    require(trace["schema"] == VERSION)
    rows = {side: inspect_run(trace["request"], trace[side]) for side in SIDES}
    provenance = (
        origin_status(origin, trace["candidate"]["release"]) if origin is not None else None
    )
    first = next((key for key in rows["candidate"]["differences"]), None)
    if (
        provenance in ("unknown", "mismatch")
        or rows["baseline"]["unknown"]
        or rows["baseline"]["differences"]
    ):
        verdict = "inconclusive"
    elif first is not None:
        verdict = "changed"
    elif rows["candidate"]["unknown"]:
        verdict = "inconclusive"
    else:
        verdict = "passed"
    return {**rows, "verdict": verdict, "origin": provenance, "first": first}


def stimulus(trace: Object, side: str) -> Object:
    return {"request": trace["request"], "route": trace[side]["route"]}


async def capture(trace: Object, old: Environment, new: Environment, timeout: float) -> None:
    """Use separate trusted workers. Keep the checkpoint out of the report."""
    request = trace["request"]
    candidate = stimulus(trace, "candidate")
    async with launch("baseline", old, timeout) as worker:
        trace["baseline"]["observed"] = await worker.call("capture", stimulus(trace, "baseline"))
    inspect_run(request, trace["baseline"])
    operation = "capture"
    if request.get("migrate"):
        async with launch("pause", old, timeout) as worker:
            checkpoint = await worker.call("pause", candidate)
        if checkpoint is None:
            raise Unavailable("No checkpoint")
        candidate["checkpoint"] = checkpoint
        operation = "resume"
    async with launch("candidate", new, timeout) as worker:
        trace["candidate"]["observed"] = await worker.call(operation, candidate)
    inspect_run(request, trace["candidate"])


async def compare_orders(
    original: Object, old: Environment, new: Environment, timeout: float, origin: Object | None
) -> tuple[Object, Object]:
    """Retain the first changed order with the fewest turns, or the first unknown, or a pass."""
    request = original["request"]
    require(request["kind"] == "resume")
    groups: dict[str, list[str]] = {"changed": [], "inconclusive": [], "passed": []}
    examples: dict[str, Object] = {}
    for order in schedules(request["calls"], request["depends"], request["mode"]):
        trial = deepcopy(original)
        trial["candidate"]["route"] = order
        await capture(trial, old, new, timeout)
        verdict = check(trial, origin)["verdict"]
        groups[verdict].append(order)
        examples.setdefault(verdict, trial)
    return next(examples[k] for k in groups if k in examples), dict(groups)


def regression(trace: Object, language: str) -> str:
    """Use reviewed outcomes only. A failing observation must not become the oracle."""
    check(trace)
    payload = json.dumps(stimulus(trace, "candidate"), separators=(",", ":"))
    oracle = json.dumps(
        expected(trace["request"], trace["candidate"]["route"]), separators=(",", ":")
    )
    if language == "pytest":
        return f"""import json

from trace_adapter import capture


def test_decision():
    got = capture(json.loads('{payload}'))
    for key, want in json.loads('{oracle}').items():
        assert type(got[key]) is type(want) and got[key] == want, key
"""
    return f"""import {{ test, expect }} from 'vitest';
import {{ capture }} from './trace_adapter.js';

test('decision', async () => {{
  const got = await capture({payload});
  expect(got).toMatchObject({oracle});
}});
"""


def load(path: Path) -> Object:
    data = read(path)
    require(len(data) <= MAX_FILE)
    return parse(data)


def main(argv: list[str]) -> None:
    cmd = argparse.ArgumentParser(prog="codetrials decision-trace")
    cmd.add_argument("case", nargs="?", type=Path)
    cmd.add_argument("--origin", type=Path, help="Stratum origin summary for the candidate release")
    cmd.add_argument("--old", type=Path, help="trusted baseline capture adapter")
    cmd.add_argument("--new", type=Path, help="trusted candidate capture adapter")
    cmd.add_argument("--old-python", type=Path, default=Path(sys.executable))
    cmd.add_argument("--new-python", type=Path, default=Path(sys.executable))
    cmd.add_argument("--sweep", action="store_true", help="try each legal candidate resume order")
    cmd.add_argument("--timeout", type=int, default=10, choices=range(1, 61), metavar="1-60")
    cmd.add_argument(
        "--export", choices=["pytest", "vitest"], help="print a test for a reviewed contract"
    )
    cmd.add_argument(
        "--plan", type=int, choices=(2, 3), help="print a plan for independent waiting calls"
    )
    cmd.add_argument("--depends", choices=("none", "A>B"), default="none")
    cmd.add_argument("--mode", choices=("batch", "per-call"), default="per-call")
    args = cmd.parse_args(argv)
    try:
        if args.plan:
            if args.case or args.origin or args.export or args.old or args.new or args.sweep:
                cmd.error("use --plan separately")
            print(json.dumps(plan(args.plan, args.depends, args.mode), indent=2))
            return
        if (
            not args.case
            or bool(args.old) != bool(args.new)
            or (args.sweep and (not args.old or args.export))
            or args.depends != "none"
            or args.mode != "per-call"
        ):
            cmd.error("provide CASE and optionally both --old and --new")
        data = load(args.case)
        trace = data
        origin = load(args.origin) if args.origin else None
        if "trace" in data and "schema" not in data:
            trace = data["trace"]
            receipt = data.get("evidence")
            require(receipt is not None or data.get("origin") is None)
            if receipt is not None:
                require(origin is None or origin == receipt)
                origin = receipt
        check(trace, origin)
        extra: Object = {}
        if args.old:
            old = Environment(args.old_python, args.old)
            new = Environment(args.new_python, args.new)
            if args.sweep:
                trace, extra["sweep"] = asyncio.run(
                    compare_orders(trace, old, new, args.timeout, origin)
                )
            else:
                asyncio.run(capture(trace, old, new, args.timeout))
        report = check(trace, origin)
        if args.export:
            print(regression(trace, args.export), end="")
            return
        print(json.dumps({**report, "trace": trace, "evidence": origin, **extra}, indent=2))
        if report["verdict"] != "passed":
            raise SystemExit(1 if report["verdict"] == "changed" else 2)
    except (ValueError, OSError, RecursionError, Unavailable) as exc:
        print("Cannot read or validate trace, origin or adapter response.", file=sys.stderr)
        raise SystemExit(2) from exc
