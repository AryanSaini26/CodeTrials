"""Review bounded JSON offline, or explicitly run trusted source and sibling adapters."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from codetrials.rollback.protocol import Environment, Object, Unavailable, launch, read
from codetrials.rules.model import SIDES, decode, pytest_source, require, review, validate
from codetrials.rules.shrink import minimize


def save(path: Path, data: str) -> None:
    with path.open("x", encoding="utf-8") as fp:
        fp.write(data)


async def capture(report: Object, envs: dict[str, Environment], timeout: float) -> Object:
    """Replace observations in full. Never keep a prior adapter result after missing data."""
    validate(report)
    require(bool(report["rule"]["reviewer"]), "Approve the rule before running adapters")
    result: Object = {
        **report,
        "observed": {"source": {}, "target": {}, "tested": report["observed"]["tested"]},
    }
    for side in SIDES:
        async with launch(side, envs[side], timeout) as worker:
            for probe in report["rule"]["probes"]:
                if not probe["exception"]:
                    value = await worker.call("observe", probe["input"])
                    if value is not None:
                        result["observed"][side][probe["id"]] = value
                        validate(result)
    return result


def main(args: list[str]) -> None:
    p = argparse.ArgumentParser(
        prog="codetrials review-rule",
        description="Compare a reviewed expectation with a sibling operation.",
    )
    p.add_argument("report", type=Path)
    p.add_argument("--approve", metavar="REVIEWER", help="write a fresh plan without measurements")
    p.add_argument(
        "--lock", type=Path, help="require the same rule and reviewer as this saved plan"
    )
    p.add_argument("--save", type=Path, help="new JSON path for the full replay")
    p.add_argument("--pytest", type=Path, help="new Python file for transferable probes only")
    p.add_argument(
        "--shrink",
        nargs=2,
        metavar=("PROBE", "LIST"),
        help="save a draft counterexample for human review",
    )
    for side in SIDES:
        p.add_argument(f"--{side}", type=Path, help=f"trusted {side} adapter script")
        p.add_argument(f"--{side}-python", type=Path, default=Path(sys.executable))
    p.add_argument("--timeout", type=float, default=10, help="seconds per trusted adapter call")
    opt = p.parse_args(args)
    try:
        report = decode(read(opt.report))
        if opt.shrink:
            require(
                bool(opt.save and opt.source and opt.target) and not (opt.pytest or opt.approve),
                "Minimizing requires both trusted adapters, --save and no export or approval",
            )
        if opt.approve is not None:
            require(
                bool(opt.save) and not (opt.source or opt.target or opt.lock or opt.pytest),
                "Approval requires --save and no other actions",
            )
            report["rule"]["reviewer"] = opt.approve
            report["observed"] = {"source": {}, "target": {}, "tested": {}}
            validate(report)
            save(opt.save, json.dumps(report, separators=(",", ":")))
            print('{"status":"approved"}')
            return
        if opt.lock:
            frozen = decode(read(opt.lock))
            require(
                json.dumps(report["rule"], sort_keys=True)
                == json.dumps(frozen["rule"], sort_keys=True),
                "Rule differs from the frozen plan",
            )
        if opt.source or opt.target:
            require(bool(opt.source and opt.target), "Specify both trusted adapters")
            require(0 < opt.timeout <= 120, "Timeout must be positive and at most 120 seconds")
            envs = {
                side: Environment(getattr(opt, f"{side}_python"), getattr(opt, side))
                for side in SIDES
            }
            if opt.shrink:
                try:
                    draft, attempts = asyncio.run(minimize(report, envs, opt.timeout, *opt.shrink))
                except TimeoutError:
                    raise ValueError("Minimization exceeded 60 seconds") from None
                save(opt.save, json.dumps(draft, separators=(",", ":")))
                print(json.dumps({"status": "draft", "subsets_checked": attempts}))
                return
            report = asyncio.run(capture(report, envs, opt.timeout))
        result = review(report)
        if opt.save:
            save(opt.save, json.dumps(report, separators=(",", ":")))
        if opt.pytest:
            save(opt.pytest, pytest_source(report))
    except (OSError, ValueError, Unavailable, RecursionError) as exc:
        if isinstance(exc, OSError):
            message = "Unable to read or create a file. Output paths must be new."
        elif type(exc) in (ValueError, Unavailable):
            message = str(exc)
        else:
            message = "Invalid report or adapter response"
        print(json.dumps({"error": message, "exit": 2}))
        raise SystemExit(2) from None
    print(json.dumps(result, sort_keys=True))
    if result["exit"]:
        raise SystemExit(result["exit"])
