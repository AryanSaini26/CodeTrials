"""Compare two patch selectors on identical tasks. Read data only, never execute patches."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Status = Literal["passed", "failed", "incomplete", "standard_failed", "absent"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    case: str = Field(min_length=1)
    suite: str = Field(min_length=1)
    status: Status


def compare(
    baseline: list[Record], candidate: list[Record]
) -> dict[str, int | dict[str, int] | list[str]]:
    """Preserve the full denominator. A missing decision is not a passing check."""

    def index(rows: list[Record]) -> dict[str, Record]:
        result = {row.case: row for row in rows}
        if len(result) != len(rows) or not result:
            raise ValueError("Expected unique, nonempty task IDs in both runs")
        return result

    left, right = index(baseline), index(candidate)
    if left.keys() != right.keys():
        raise ValueError("Task set changed. Mark missing candidates absent explicitly.")
    matrix: Counter[str] = Counter()
    gained: list[str] = []
    lost: list[str] = []
    regressions: list[str] = []
    unknown: list[str] = []
    for case in sorted(left):
        before, after = left[case], right[case]
        if before.suite != after.suite:
            raise ValueError(f"Suite changed on {case}")
        a, b = before.status, after.status
        matrix[f"{a} -> {b}"] += 1
        if a != "passed" and b == "passed":
            gained.append(case)
        if a == "passed" and b != "passed":
            lost.append(case)
        if a == "passed" and b in ("failed", "standard_failed"):
            regressions.append(case)
        if "incomplete" in (a, b):
            unknown.append(case)
    return {
        "tasks": len(left),
        "baseline_passes": sum(r.status == "passed" for r in baseline),
        "candidate_passes": sum(r.status == "passed" for r in candidate),
        "net": len(gained) - len(lost),
        "gained_pass": gained,
        "lost_pass": lost,
        "observed_regressions": regressions,
        "incomplete_either": unknown,
        "transitions": dict(sorted(matrix.items())),
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--fail-on-loss", action="store_true", help="Also flag lost coverage")
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Exit 1 only on observed pass-to-failure transitions",
    )
    parser.add_argument(
        "--fail-on-incomplete",
        action="store_true",
        help="Exit 1 if a task lacks a complete evaluation in either run",
    )
    args = parser.parse_args(argv)
    parse = TypeAdapter(list[Record]).validate_json
    try:
        result = compare(parse(args.baseline.read_bytes()), parse(args.candidate.read_bytes()))
    except (OSError, ValueError) as exc:
        parser.error(f"Check both run files. {exc}")
    print(json.dumps(result, indent=2))
    if (
        (args.fail_on_loss and result["lost_pass"])
        or (args.fail_on_regression and result["observed_regressions"])
        or (args.fail_on_incomplete and result["incomplete_either"])
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
