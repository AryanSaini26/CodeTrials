"""Find preservation tests from another patch using four trusted JUnit runs."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from codetrials.junit_review import Results, read_report


def recover(
    candidate: Results, earlier_base: Results, earlier_control: Results, earlier_head: Results
) -> dict[str, object]:
    """Only call a test a regression if it passed twice and failed on the proposed code."""
    if earlier_base.keys() != earlier_control.keys() or earlier_base.keys() != earlier_head.keys():
        raise ValueError("Use the same earlier suite on base, earlier code and candidate code")
    if not candidate.keys() & earlier_base.keys():
        raise ValueError("No shared test IDs. Check the suite selection and JUnit naming")
    rows: list[dict[str, str]] = []
    counts = dict.fromkeys(("lost", "preserved", "unconfirmed"), 0)
    for key in sorted(earlier_head.keys() - candidate.keys()):
        before, control, after = earlier_base[key], earlier_control[key], earlier_head[key]
        state = "unconfirmed"
        if before == control == "passed":
            if after in ("failed", "error"):
                state = "lost"
            elif after == "passed":
                state = "preserved"
        counts[state] += 1
        rows.append(
            dict(
                classname=key[0],
                name=key[1],
                base=before,
                earlier=control,
                candidate=after,
                state=state,
            )
        )
    return {
        "version": "codetrials.recover.v1",
        "candidate_tests": len(candidate),
        "candidate_passed": sum(value == "passed" for value in candidate.values()),
        "earlier_tests": len(earlier_base),
        "earlier_only": rows,
        **counts,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="codetrials recover-tests", description=__doc__)
    parser.add_argument("candidate", type=Path, help="Candidate suite on candidate code")
    parser.add_argument("base", type=Path, help="Earlier suite on base code")
    parser.add_argument("control", type=Path, help="Earlier suite on earlier code")
    parser.add_argument("head", type=Path, help="Earlier suite on candidate code")
    parser.add_argument("--fail-on-loss", action="store_true", help="Exit 1 for a lost behavior")
    args = parser.parse_args(argv)
    try:
        result = recover(
            read_report(args.candidate),
            read_report(args.base),
            read_report(args.control),
            read_report(args.head),
        )
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if args.fail_on_loss and result["lost"]:
        raise SystemExit(1)
