"""Compare two patch selectors on identical tasks. Read data only, never execute patches."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Literal, NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Status = Literal["passed", "failed", "incomplete", "standard_failed", "absent"]


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    case: str = Field(min_length=1)
    suite: str = Field(min_length=1)


class Record(Task):
    status: Status


class ManifestEntry(Task):
    repository: str = Field(min_length=1)


class Summary(TypedDict):
    tasks: int
    baseline_passes: int
    candidate_passes: int
    net: int
    gained_pass: list[str]
    lost_pass: list[str]
    jointly_scored: int
    observed_gains: list[str]
    observed_regressions: list[str]
    incomplete_either: list[str]
    absent_either: list[str]
    transitions: dict[str, int]


class Comparison(Summary):
    manifest_sha256: NotRequired[str]
    repositories: NotRequired[dict[str, Summary]]
    repository_losses: NotRequired[list[str]]
    task_weighted_change_pp: NotRequired[float]
    repository_weighted_change_pp: NotRequired[float]


def _index[T: Task](rows: list[T], name: str) -> dict[str, T]:
    result = {row.case: row for row in rows}
    if len(result) != len(rows) or not result:
        raise ValueError(f"Expected unique, nonempty task IDs in {name}")
    return result


def read_manifest(path: Path) -> list[ManifestEntry]:
    return TypeAdapter(list[ManifestEntry]).validate_json(path.read_bytes())


def manifest_sha256(entries: list[ManifestEntry]) -> str:
    expected = _index(entries, "manifest")
    canonical = json.dumps(
        [expected[key].model_dump() for key in sorted(expected)],
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def _summarize(pairs: list[tuple[Record, Record]]) -> Summary:
    matrix: Counter[str] = Counter()
    gained: list[str] = []
    lost: list[str] = []
    observed_gains: list[str] = []
    regressions: list[str] = []
    unknown: list[str] = []
    absent: list[str] = []
    for before, after in pairs:
        case = before.case
        a, b = before.status, after.status
        matrix[f"{a} -> {b}"] += 1
        if a != "passed" and b == "passed":
            gained.append(case)
        if a == "passed" and b != "passed":
            lost.append(case)
        if a in ("failed", "standard_failed") and b == "passed":
            observed_gains.append(case)
        if a == "passed" and b in ("failed", "standard_failed"):
            regressions.append(case)
        if "incomplete" in (a, b):
            unknown.append(case)
        if "absent" in (a, b):
            absent.append(case)
    return {
        "tasks": len(pairs),
        "baseline_passes": sum(a.status == "passed" for a, _ in pairs),
        "candidate_passes": sum(b.status == "passed" for _, b in pairs),
        "net": len(gained) - len(lost),
        "gained_pass": gained,
        "lost_pass": lost,
        "jointly_scored": len(pairs) - len(set(unknown) | set(absent)),
        "observed_gains": observed_gains,
        "observed_regressions": regressions,
        "incomplete_either": unknown,
        "absent_either": absent,
        "transitions": dict(sorted(matrix.items())),
    }


def compare(
    baseline: list[Record],
    candidate: list[Record],
    *,
    manifest: list[ManifestEntry] | None = None,
) -> Comparison:
    """Validate both runs against each other and optionally an independent task set."""
    left, right = _index(baseline, "baseline"), _index(candidate, "candidate")
    if left.keys() != right.keys():
        raise ValueError("Task set changed. Mark missing candidates absent explicitly.")
    expected = _index(manifest, "manifest") if manifest is not None else None
    if expected is not None and expected.keys() != left.keys():
        missing = sorted(expected.keys() - left.keys())
        extra = sorted(left.keys() - expected.keys())
        raise ValueError(f"Manifest mismatch. Missing {missing}, unexpected {extra}")
    pairs = [(left[key], right[key]) for key in sorted(left)]
    groups: defaultdict[str, list[tuple[Record, Record]]] = defaultdict(list)
    for before, after in pairs:
        if before.suite != after.suite:
            raise ValueError(f"Suite changed on {before.case}")
        if expected is not None:
            entry = expected[before.case]
            if before.suite != entry.suite:
                raise ValueError(f"Suite does not match manifest on {before.case}")
            groups[entry.repository].append((before, after))

    report: Comparison = {**_summarize(pairs)}
    if expected is not None:
        report["manifest_sha256"] = manifest_sha256(list(expected.values()))
        repos = {name: _summarize(groups[name]) for name in sorted(groups)}
        report["repositories"] = repos
        report["repository_losses"] = [name for name, row in repos.items() if row["net"] < 0]
        report["task_weighted_change_pp"] = round(100 * report["net"] / report["tasks"], 6)
        report["repository_weighted_change_pp"] = round(
            mean(100 * row["net"] / row["tasks"] for row in repos.values()), 6
        )
    return report


def read_pair(baseline: Path, candidate: Path, manifest: Path | None = None) -> Comparison:
    parse = TypeAdapter(list[Record]).validate_json
    tasks = read_manifest(manifest) if manifest else None
    return compare(parse(baseline.read_bytes()), parse(candidate.read_bytes()), manifest=tasks)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument(
        "--manifest", type=Path, help="Trusted JSON array of case, suite, repository"
    )
    parser.add_argument(
        "--fail-on-repository-loss",
        action="store_true",
        help="Exit 1 if any repository has fewer confirmed passes (requires --manifest)",
    )
    parser.add_argument("--fail-on-loss", action="store_true", help="Also flag lost coverage")
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Exit 1 only on observed pass-to-failure transitions",
    )
    parser.add_argument(
        "--fail-on-incomplete",
        action="store_true",
        help="Exit 1 if either run has a task explicitly marked incomplete",
    )
    parser.add_argument(
        "--fail-on-unscored",
        action="store_true",
        help="Exit 1 if either run has an absent or incomplete decision",
    )
    args = parser.parse_args(argv)
    if args.fail_on_repository_loss and not args.manifest:
        parser.error("--fail-on-repository-loss requires --manifest")
    try:
        result = read_pair(args.baseline, args.candidate, args.manifest)
    except (OSError, ValueError) as exc:
        parser.error(f"Check both runs and any manifest. {exc}")
    print(json.dumps(result, indent=2))
    if (
        (args.fail_on_loss and result["lost_pass"])
        or (args.fail_on_regression and result["observed_regressions"])
        or (args.fail_on_incomplete and result["incomplete_either"])
        or (args.fail_on_unscored and (result["absent_either"] or result["incomplete_either"]))
        or (args.fail_on_repository_loss and result.get("repository_losses"))
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
