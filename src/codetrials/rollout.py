"""Recheck a frozen set of selector comparisons and enforce per-group rollout policies."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from pydantic import Field

from codetrials.job_comparison import Run, read_run
from codetrials.job_evidence import (
    Digest,
    Label,
    Plan,
    Record,
    Revision,
    digest,
    parse,
    read_matrix,
)
from codetrials.selector_review import evaluate, validate_controls


class Change(Record):
    id: Label
    group: Label
    base: Revision
    head: Revision
    baseline: Label
    control: Label
    trial: Label


class Manifest(Record):
    version: Literal["codetrials.rollout.v1"]
    changes: list[Change] = Field(min_length=1)
    expected_sha256: dict[Label, Digest]

    def check(self) -> None:
        for field in ("id", "head"):
            if len({getattr(c, field) for c in self.changes}) != len(self.changes):
                raise ValueError(f"Duplicate change {field}")
        parents = {c.baseline for c in self.changes}
        candidates = [name for c in self.changes for name in (c.control, c.trial)]
        if parents.intersection(candidates) or len(set(candidates)) != len(candidates):
            raise ValueError("Only baseline directories may be reused")
        pins = self.expected_sha256
        if set(pins) != parents.union(candidates):
            raise ValueError("Expected one matrix pin for every referenced directory and no extras")
        if len(set(pins.values())) != len(pins):
            raise ValueError("A matrix was reused under different names")


def _directory(parent: Path, name: str) -> Path:
    directory = parent / name
    if directory.is_symlink() or directory.resolve().parent != parent:
        raise ValueError(f"Expected a direct child directory for {name}")
    return directory


def freeze(path: Path) -> Manifest:
    """Validate controls and pin each matrix before any jobs run."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        fields = list(Change.model_fields)
        if next(rows, None) != fields:
            raise ValueError("Expected CSV header " + ",".join(fields))
        changes = [Change.model_validate(dict(zip(fields, row, strict=True))) for row in rows]
    parent = path.resolve().parent
    pins: dict[str, str] = {}

    def load(name: str, commit: str) -> Plan:
        matrix, pin = read_matrix(_directory(parent, name) / "expected.json", commit)
        if pins.setdefault(name, pin) != pin:
            raise ValueError(f"Matrix {name} changed during planning")
        return matrix.plan

    for change in changes:
        validate_controls(
            load(change.baseline, change.base),
            load(change.control, change.head),
            load(change.trial, change.head),
            None,
        )
    manifest = Manifest(
        version="codetrials.rollout.v1", changes=changes, expected_sha256=dict(sorted(pins.items()))
    )
    manifest.check()
    return manifest


def freeze_main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="codetrials freeze-rollout", description=freeze.__doc__)
    parser.add_argument("changes", type=Path, help="CSV beside the planned job directories")
    args = parser.parse_args(argv)
    try:
        manifest = freeze(args.changes)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(manifest.model_dump(), indent=2))


class Policy(Record):
    min_group_recall: int | None = Field(default=None, ge=0, le=100)
    min_group_changes: int | None = Field(default=None, ge=1)
    max_early_tests: int | None = Field(default=None, ge=0)
    max_extra_worker_ms: int | None = Field(default=None, ge=0)
    require_stable: bool = False
    fail_on_change_loss: bool = False
    fail_on_test_loss: bool = False


class Detections(Record):
    eligible_failures: int
    gained: list[str]
    lost: list[str]
    both: list[str]
    neither: list[str]
    unstable: list[str]
    excluded: dict[str, int]


@dataclass(frozen=True)
class Effort:
    selected_tests: int
    early_executions: int
    early_job_ms: int

    @classmethod
    def measure(cls, run: Run) -> Effort:
        selected = sum(batch == "early" for batch, _ in run.review.history)
        return cls(selected, selected * run.plan.attempts, run.review.early_job_ms)


@dataclass(frozen=True)
class Observation:
    id: str
    group: str
    head: str
    outcome: str
    tests: Detections
    control: Effort
    trial: Effort

    @classmethod
    def compare(cls, change: Change, base: Run, control: Run, trial: Run) -> Observation:
        tests = Detections.model_validate(evaluate(base, control, trial)["comparison"])
        if not tests.eligible_failures:
            outcome = "unscored"
        elif tests.both or (tests.lost and tests.gained):
            outcome = "both"
        elif tests.gained:
            outcome = "gained"
        elif tests.lost:
            outcome = "lost"
        else:
            outcome = "neither"
        return cls(
            change.id,
            change.group,
            change.head,
            outcome,
            tests,
            Effort.measure(control),
            Effort.measure(trial),
        )


@dataclass(frozen=True)
class Rates:
    eligible: int
    gained: int
    lost: int
    both: int
    neither: int
    control_hits: int
    trial_hits: int
    control_recall: float | None
    trial_recall: float | None

    @classmethod
    def from_counts(cls, gained: int, lost: int, both: int, neither: int) -> Rates:
        total = gained + lost + both + neither
        return cls(
            total,
            gained,
            lost,
            both,
            neither,
            lost + both,
            gained + both,
            (lost + both) / total if total else None,
            (gained + both) / total if total else None,
        )


@dataclass(frozen=True)
class Summary:
    observed: int
    unscored: int
    unstable_changes: int
    changes: Rates
    test_pairs: Rates
    control: Effort
    trial: Effort


def summarize(rows: list[Observation]) -> Summary:
    counts = Counter(r.outcome for r in rows)

    def effort(values: list[Effort]) -> Effort:
        return Effort(
            sum(e.selected_tests for e in values),
            sum(e.early_executions for e in values),
            sum(e.early_job_ms for e in values),
        )

    return Summary(
        len(rows),
        counts["unscored"],
        sum(bool(r.tests.unstable) for r in rows),
        Rates.from_counts(counts["gained"], counts["lost"], counts["both"], counts["neither"]),
        Rates.from_counts(
            sum(len(r.tests.gained) for r in rows),
            sum(len(r.tests.lost) for r in rows),
            sum(len(r.tests.both) for r in rows),
            sum(len(r.tests.neither) for r in rows),
        ),
        effort([r.control for r in rows]),
        effort([r.trial for r in rows]),
    )


def blockers(rows: list[Observation], summary: Summary, policy: Policy) -> list[str]:
    issues: list[str] = []
    score = summary.changes
    minimum = policy.min_group_recall
    if minimum is not None:
        if score.eligible == 0:
            issues.append("no_comparable_changes")
        elif score.trial_hits * 100 < score.eligible * minimum:
            issues.append("below_change_recall")
    if policy.min_group_changes is not None and score.eligible < policy.min_group_changes:
        issues.append("too_few_changes")
    budget = policy.max_early_tests
    if budget is not None and any(r.trial.selected_tests > budget for r in rows):
        issues.append("early_test_budget")
    extra = summary.trial.early_job_ms - summary.control.early_job_ms
    if policy.max_extra_worker_ms is not None and extra > policy.max_extra_worker_ms:
        issues.append("extra_worker_time")
    if policy.require_stable and summary.unstable_changes:
        issues.append("inconsistent_outcomes")
    if policy.fail_on_change_loss and score.lost:
        issues.append("lost_change")
    if policy.fail_on_test_loss and summary.test_pairs.lost:
        issues.append("lost_test")
    return issues


@dataclass(frozen=True)
class Review:
    manifest_sha256: str
    policy: Policy
    verified_jobs: int
    overall: Summary
    groups: dict[str, Summary]
    blocked_by: dict[str, list[str]]
    changes: list[Observation]

    @property
    def status(self) -> str:
        return "blocked" if self.blocked_by else "reported"

    def json(self) -> str:
        data = {"status": self.status, "test_file_evidence": "selection", **asdict(self)}
        return json.dumps(data, default=lambda model: model.model_dump(), indent=2)


def review(path: Path, policy: Policy, expected: str | None = None) -> Review:
    raw = path.read_bytes()
    pin = digest(raw)
    if expected is not None and pin != expected:
        raise ValueError("Manifest digest mismatch")
    manifest = parse(Manifest, raw)
    manifest.check()
    parent = path.resolve().parent
    verified_jobs = 0

    def load(name: str, commit: str) -> Run:
        nonlocal verified_jobs
        run = read_run(_directory(parent, name), commit)
        if run.expected_hash != manifest.expected_sha256[name]:
            raise ValueError(f"Unexpected job matrix in {name}")
        verified_jobs += len(run.review.result_hashes)
        return run

    # Keep only one baseline resident. Sorting lets us reuse it without allowing a
    # second row to bind the same directory to a different parent revision.
    rows: list[Observation] = []
    previous: str | None = None
    base: Run | None = None
    for change in sorted(manifest.changes, key=lambda c: (c.baseline, c.id)):
        try:
            if base is None or previous != change.baseline:
                base = load(change.baseline, change.base)
                previous = change.baseline
            elif base.plan.selection.head != change.base:
                raise ValueError("Shared baseline commits differ")
            rows.append(
                Observation.compare(
                    change, base, load(change.control, change.head), load(change.trial, change.head)
                )
            )
        except (ValueError, OSError) as exc:
            raise ValueError(f"Change {change.id}. {exc}") from exc

    rows.sort(key=lambda row: (row.group, row.id))
    grouped: dict[str, list[Observation]] = {}
    for row in rows:
        grouped.setdefault(row.group, []).append(row)
    groups = {key: summarize(batch) for key, batch in grouped.items()}
    blocked = {
        key: issues
        for key, batch in grouped.items()
        if (issues := blockers(batch, groups[key], policy))
    }
    return Review(pin, policy, verified_jobs, summarize(rows), groups, blocked, rows)


def markdown(report: Review) -> str:
    """Render manifest labels without raw test IDs, test output or filesystem paths."""
    lines = [
        f"## Selector review · {report.status}",
        "",
        f"{report.verified_jobs} verified jobs across {report.overall.observed} changes.",
        "",
        "| Group | Control | Trial | Unscored | Lost changes | Lost tests | Unstable changes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, summary in [("All changes", report.overall), *report.groups.items()]:
        r = summary.changes
        old = f"{r.control_hits}/{r.eligible}" if r.eligible else "n/a"
        new = f"{r.trial_hits}/{r.eligible}" if r.eligible else "n/a"
        lines.append(
            f"| `{name}` | {old} | {new} | {summary.unscored} | {r.lost} | "
            f"{summary.test_pairs.lost} | {summary.unstable_changes} |"
        )
    old_work, new_work = report.overall.control, report.overall.trial
    lines.extend(
        [
            "",
            f"Early worker time was {old_work.early_job_ms} ms for control and "
            f"{new_work.early_job_ms} ms for trial. This sums all shards and attempts.",
        ]
    )
    if report.blocked_by:
        lines.extend(["", "### Blocked groups", ""])
        policy = report.policy
        descriptions = {
            "below_change_recall": f"trial caught fewer than {policy.min_group_recall}% of changes",
            "too_few_changes": f"fewer than {policy.min_group_changes} eligible changes",
            "no_comparable_changes": "no comparable failures to score",
            "early_test_budget": f"more than {policy.max_early_tests} early tests on one change",
            "extra_worker_time": f"over {policy.max_extra_worker_ms} ms of extra early worker time",
            "inconsistent_outcomes": "conflicting test results",
            "lost_change": "missed a change that control detected",
            "lost_test": "missed a failing test that control detected",
        }
        for group, reasons in report.blocked_by.items():
            lines.append(f"- `{group}` — " + ", ".join(descriptions[r] for r in reasons))
    misses = [r.id for r in report.changes if r.outcome in ("lost", "neither")]
    if misses:
        labels = ", ".join(f"`{key}`" for key in misses[:10])
        lines.extend(["", f"### Trial misses ({len(misses)})", "", labels])
        if len(misses) > 10:
            lines.append(f"See JSON for {len(misses) - 10} more.")
    lines.extend(["", f"Manifest SHA-256 `{report.manifest_sha256}`"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="codetrials review-rollout", description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--expect-sha256", help="Independently pinned SHA-256 of the manifest")
    parser.add_argument("--min-group-recall", type=int, help="Trial change recall in percent")
    parser.add_argument("--min-group-changes", type=int, help="Minimum eligible changes per group")
    parser.add_argument(
        "--max-early-tests", type=int, help="Trial budget per change before repeats"
    )
    parser.add_argument(
        "--max-extra-worker-ms", type=int, help="Extra early worker time allowed per group"
    )
    parser.add_argument("--fail-on-change-loss", action="store_true")
    parser.add_argument("--fail-on-test-loss", action="store_true")
    parser.add_argument("--require-stable", action="store_true")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    try:
        policy = Policy(**{k: getattr(args, k) for k in Policy.model_fields})
        report = review(args.manifest, policy, args.expect_sha256)
    except (OSError, ValueError) as exc:
        if args.format == "markdown":
            print("## Invalid selector evidence\n\nRun JSON mode locally for details.")
        else:
            print(json.dumps({"status": "invalid", "problems": [str(exc)]}, indent=2))
        raise SystemExit(2) from exc
    print(markdown(report) if args.format == "markdown" else report.json())
    if report.blocked_by:
        raise SystemExit(1)
