"""Compare records offline, or explicitly run trusted local adapters."""

import argparse
import asyncio
import base64
import json
import math
import os
import sys
from pathlib import Path

from pydantic import ValidationError

from codetrials.fixes.replay import run
from codetrials.fixes.review import Archive, Comparison, include_previous, report, utc
from codetrials.rollback.protocol import LIMIT, Environment, Unavailable, pack, parse, read

_TEST = '''"""Local review choice. Set CT_ADAPTER to the trusted Python file under test."""

import base64
import json
import os
import runpy


def test_reviewed_behavior():
    record = json.loads(base64.b64decode("PAYLOAD"))
    observe = runpy.run_path(os.environ["CT_ADAPTER"])["observe"]
    actual = observe(record["input"])
    assert json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(
        record["expected"], sort_keys=True, allow_nan=False
    )
'''


def main(args: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="codetrials compare-fixes",
        description="Compare two JSON outcomes per case. Differences are advisory.",
        epilog="Only pass trusted local adapters. Separate processes are not sandboxes.",
    )
    parser.add_argument("comparison", type=Path)
    parser.add_argument("--history", type=Path, help="Additional dated reviewer decisions")
    parser.add_argument(
        "--replay-history",
        action="store_true",
        help="Also run active approved inputs missing from this comparison",
    )
    parser.add_argument("--as-of", type=utc, help="UTC cutoff, e.g. 2026-12-28T12:00:00Z")
    for side in ("left", "right"):
        parser.add_argument("--" + side, type=Path, help="Trusted adapter declaring observe(input)")
        parser.add_argument("--" + side + "-python", type=Path)
    parser.add_argument("--reduce", type=int, default=0, help="Maximum deletion probes (0..128)")
    parser.add_argument("--timeout", type=float, default=5, help="Seconds per worker call")
    parser.add_argument("--json", action="store_true", help="Print full results, including values")
    parser.add_argument("--test", type=Path, help="Create a private pytest file for one choice")
    parser.add_argument("--case", help="Case ID for the test")
    parser.add_argument("--choose", choices=("left", "right"), help="Explicit test expectation")
    opts = parser.parse_args(args)
    if bool(opts.left) != bool(opts.right) or (
        not opts.left
        and (opts.replay_history or opts.reduce or opts.left_python or opts.right_python)
    ):
        parser.error("Supply both --left and --right to run trusted code")
    if not 0 <= opts.reduce <= 128 or not math.isfinite(opts.timeout) or not 0 < opts.timeout <= 60:
        parser.error("Choose 0..128 probes and a timeout in (0, 60]")
    selected = [opts.test, opts.case, opts.choose]
    if any(selected) and not all(selected):
        parser.error("Use --test, --case and --choose together")
    try:
        raw = parse(read(opts.comparison))
        if opts.history:
            suite = Comparison.model_validate(raw)
            extra = Archive.model_validate(parse(read(opts.history)))
            raw["history"] = [*suite.history, *extra.history]
        if opts.as_of:
            raw["as_of"] = opts.as_of
        suite = Comparison.model_validate(raw)
        if opts.replay_history:
            suite = include_previous(suite)
        builds = None
        if opts.left:
            suite, builds = asyncio.run(
                run(
                    suite,
                    Environment(opts.left_python or Path(sys.executable), opts.left),
                    Environment(opts.right_python or Path(sys.executable), opts.right),
                    opts.reduce,
                    opts.timeout,
                )
            )
        result = report(suite, builds)
        if len(pack(result)) > LIMIT:
            raise ValueError("Comparison report exceeds 256 KiB")
        if opts.test:
            case = next((row for row in suite.cases if row.id == opts.case), None)
            if case is None:
                raise ValueError("Unknown test case")
            data = pack(
                {
                    "input": case.input,
                    "expected": getattr(case, opts.choose),
                    "scope": suite.scope,
                    "version": suite.version,
                    "choice": opts.choose,
                    "left": result["left"],
                    "right": result["right"],
                }
            )
            payload = base64.b64encode(data).decode()
            with os.fdopen(
                os.open(opts.test, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                "w",
                encoding="utf-8",
            ) as output:
                output.write(_TEST.replace("PAYLOAD", payload))
    except (ValidationError, OSError, ValueError, RecursionError, Unavailable) as error:
        if isinstance(error, ValidationError):
            loc = error.errors(include_input=False)[0]["loc"]
            parser.error("Invalid comparison record at " + json.dumps(loc))
        if isinstance(error, Unavailable):
            parser.error(str(error))
        if isinstance(error, FileExistsError):
            parser.error("Refusing to overwrite an existing file")
        parser.error("Check JSON, paths, supplied results, test ID and report size")
    if opts.json:
        print(pack(result).decode())
    else:
        print(f"{result['differences']} of {len(suite.cases)} inputs differ ({result['basis']}).")
        if result["witness"]:
            print(f"Suggested case: {result['witness']}")
        for row in result["cases"]:
            print(row["id"], json.dumps(row["path"]) if row["path"] else "same", row["guidance"])
