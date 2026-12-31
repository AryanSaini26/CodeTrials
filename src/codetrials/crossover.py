"""Check upgrades and rollbacks while holding each release's test identities fixed."""

import argparse
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from codetrials.junit_review import Results, compare, read_report


def direction(control: Results, swap: Results, other_control: Results) -> dict[str, int]:
    if control.keys() != swap.keys():
        raise ValueError("Test IDs changed within a fixed suite. Check collection and shards.")
    if any(v not in {"passed", "skipped"} for v in control.values()):
        raise ValueError("Control has a failure, error or retry. Re-establish a clean baseline.")
    if "passed" not in control.values():
        raise ValueError("A control needs at least one clean pass.")
    report = compare(control, swap)
    losses = [k for k, v in control.items() if v == "passed" and swap[k] != "passed"]
    outcomes = Counter(swap[k] for k in losses)
    return {
        "tests": len(control),
        "control_skips": report.baseline.skipped,
        "clean_passes_lost": len(losses),
        "failed": outcomes["failed"],
        "errors": outcomes["error"],
        "skipped": outcomes["skipped"],
        "retry_only": outcomes["flaky"],
        "lost_id_absent_from_other_suite": sum(k not in other_control for k in losses),
        "previously_skipped_now_failing": sum(
            v == "skipped" and swap[k] in {"failed", "error"} for k, v in control.items()
        ),
        "nonpassing_on_swap": len(swap) - report.candidate.clean_passes,
    }


def crossover(aa: Results, ab: Results, ba: Results, bb: Results) -> dict[str, dict[str, int]]:
    return {"upgrade": direction(aa, ab, bb), "rollback": direction(bb, ba, aa)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name, label in [
        ("aa", "old tests on old code"),
        ("ab", "old tests on new code"),
        ("ba", "new tests on old code"),
        ("bb", "new tests on new code"),
    ]:
        parser.add_argument(name, type=Path, help=label)
    parser.add_argument("--pytest-subtests", type=int, nargs=4, metavar=("AA", "AB", "BA", "BB"))
    parser.add_argument("--fail-on-loss", action="store_true", help="Exit 1 for a lost clean pass")
    args = parser.parse_args(argv)
    counts: list[int | None] = args.pytest_subtests or [None] * 4
    try:
        aa, ab, ba, bb = (
            read_report(p, subtests=n)
            for p, n in zip((args.aa, args.ab, args.ba, args.bb), counts, strict=True)
        )
        report = crossover(aa, ab, ba, bb)
    except (OSError, ValueError, ET.ParseError, LookupError) as exc:
        parser.error(str(exc))
    print(json.dumps({"format": "codetrials.crossover.v1", **report}, indent=2))
    if args.fail_on_loss and any(r["clean_passes_lost"] for r in report.values()):
        raise SystemExit(1)
