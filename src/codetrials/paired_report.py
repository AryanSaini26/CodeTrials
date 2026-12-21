"""Compare two sets of attempts without treating retries as independent bugs."""
import argparse
import json
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

Slot = tuple[str, str, int]
Verdicts = dict[Slot, bool]
Rows = list[dict[str, Any]]


def read_rows(data: Rows | dict[str, Rows], mode: str, method: str | None) -> Verdicts:
    """Require a unique outcome per case, retrieval method and random seed."""
    rows = data["rows"] if isinstance(data, dict) else data
    records: Verdicts = {}
    for row in rows:
        if row.get("mode", "direct") != mode:
            continue
        if method is not None and row["method"] != method:
            continue
        case, retrieval, seed = row["case"], row["method"], row["seed"]
        if type(case) is not str or type(retrieval) is not str or type(seed) is not int:
            raise ValueError("Invalid case, method or seed")
        slot = (case, retrieval, seed)
        if slot in records:
            raise ValueError(f"Duplicate trial {slot!r}")
        if not case or not retrieval or not isinstance(row["status"], str) or not row["status"]:
            raise ValueError(f"Incomplete trial {slot!r}")
        if "strict" in row and type(row["strict"]) is not bool:
            raise ValueError("Strict outcomes must be Boolean")
        passed = row["status"] == "verified"
        if row.get("fixed", passed) is not passed:
            raise ValueError("Conflicting outcomes")
        if "behavior" in row and (
            type(row["behavior"]) is not bool or row.get("strict") is not True or not passed
        ):
            raise ValueError("Behavior outcomes require an upstream pass and a Boolean")
        records[slot] = passed and row.get("strict", True) and row.get("behavior", True)
    if not records:
        raise ValueError("Empty selection")
    return records


def unique_wins(records: Verdicts) -> dict[str, int]:
    wins: dict[str, list[bool]] = defaultdict(list)
    for (case, _, _), green in records.items():
        wins[case].append(green)
    return {
        "attempts": len(records),
        "passes": sum(records.values()),
        "distinct_cases": len(wins),
        "cases_with_any_pass": sum(any(v) for v in wins.values()),
        "cases_with_every_pass": sum(all(v) for v in wins.values()),
    }


def panel(slots: Iterable[Slot]) -> dict[str, set[tuple[str, int]]]:
    cases: dict[str, set[tuple[str, int]]] = defaultdict(set)
    for case, method, seed in slots:
        cases[case].add((method, seed))
    return cases


def compare(before: Verdicts, after: Verdicts) -> dict[str, Any]:
    """Pair every trial and fail closed if a bug has fewer scheduled attempts."""
    if not before or before.keys() != after.keys():
        raise ValueError("Mismatched trial coordinates")
    grid = panel(before)
    if len({frozenset(v) for v in grid.values()}) != 1:
        raise ValueError("Incomplete case coverage")
    schedule = next(iter(grid.values()))
    if len({x[0] for x in schedule}) * len({x[1] for x in schedule}) != len(schedule):
        raise ValueError("Missing method/seed pair")
    changes = Counter((before[s], after[s]) for s in before)
    return {
        "before": unique_wins(before),
        "after": unique_wins(after),
        "gained": changes[False, True],
        "lost": changes[True, False],
        "retained": changes[True, True],
        "failed_both": changes[False, False],
        "by_case": {
            c: [sum(m[c, r, s] for r, s in schedule) for m in (before, after)]
            for c in sorted(grid)
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("replacement", type=Path)
    parser.add_argument("--before", default="direct")
    parser.add_argument("--after", required=True)
    parser.add_argument("--method")
    args = parser.parse_args()
    old = read_rows(json.loads(args.original.read_text()), args.before, args.method)
    new = read_rows(json.loads(args.replacement.read_text()), args.after, args.method)
    print(json.dumps(compare(old, new), indent=2))


if __name__ == "__main__":
    main()
