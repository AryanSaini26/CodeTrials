"""Evaluate several frozen orderings on the same paired reference runs."""

import argparse
import json
from collections import Counter
from math import sqrt
from pathlib import Path
from statistics import median
from typing import Literal

from pydantic import Field

from codetrials.job_evidence import Digest, Label, Record, Revision, digest, parse


class Change(Record):
    project: Label
    base: Revision
    head: Revision
    choices: dict[Label, list[Label]]


class Design(Record):
    schema_id: Literal["codetrials.window.v1"]
    changes: list[Change] = Field(min_length=1)
    prospective: bool = False
    baseline: Label
    budgets: list[int] = Field(min_length=1)
    minimum_changes: int = Field(gt=0)
    minimum_failures: int = Field(gt=0)
    threshold_percent: int = Field(gt=0, le=100)


class Run(Record):
    inventory: Digest
    elapsed_us: int = Field(gt=0)
    executed: int = Field(gt=0)
    skipped: int = Field(ge=0)
    unavailable: list[Label]
    # Elapsed from launching the reference run until each failing test reported.
    failures: dict[Label, int]


class Observation(Record):
    project: Label
    head: Revision
    runs: list[Run] = Field(max_length=2)


class Window(Record):
    design: Digest
    kind: Literal["historical", "reversion", "prospective"]
    changes: list[Observation]


class Cell(Record):
    project: str
    policy: str
    budget: int
    changes: int
    proposed: int
    selected: int
    detected: int
    stable: int
    lower_percent: float | None
    missed_changes: list[str]
    lost: list[str]
    clears: bool


def lower_percent(hits: int, total: int) -> float | None:
    """Lower endpoint of the 95% Wilson score interval, per failing revision."""
    if not total:
        return None
    z = 1.959963984540054
    proportion = hits / total
    margin = z * sqrt(hits * (1 - proportion) + z**2 / 4)
    return 100 * max(0.0, hits + z**2 / 2 - margin) / (total + z**2)


def validate(d: Design, w: Window) -> list[str]:
    keys = [(item.project, item.head) for item in d.changes]
    if len(set(keys)) != len(keys) or keys != [(obs.project, obs.head) for obs in w.changes]:
        raise ValueError("Expected every planned change exactly once in manifest order")
    if d.budgets != sorted(set(d.budgets)) or min(d.budgets) < 1:
        raise ValueError("Use unique increasing positive budgets")
    policies = sorted(d.changes[0].choices)
    if len(policies) < 2 or d.baseline not in policies:
        raise ValueError("Include the baseline and at least one candidate")
    for change, obs in zip(d.changes, w.changes, strict=True):
        if change.project == "*":
            raise ValueError("Reserved aggregate project")
        if change.base == change.head or sorted(change.choices) != policies:
            raise ValueError("Each change needs two revisions and the same policies")
        pool: set[str] = set()
        for choices in change.choices.values():
            if len(choices) != len(set(choices)) or len(choices) > max(d.budgets):
                raise ValueError("Invalid shortlist or duplicate selector")
            pool.update(choices)
        for run in obs.runs:
            missing = set(run.unavailable)
            if (
                len(missing) != len(run.unavailable)
                or not missing <= pool
                or missing.intersection(run.failures)
                or len(set(run.failures) | (pool - missing)) > run.executed
            ):
                raise ValueError("Inconsistent test inventory")
            if any(time <= 0 or time > run.elapsed_us for time in run.failures.values()):
                raise ValueError("Failure outside the run")
    return policies


def classification(obs: Observation) -> str:
    if len(obs.runs) != 2:
        return "incomplete"
    a, b = obs.runs
    if (
        a.inventory != b.inventory
        or a.executed != b.executed
        or a.skipped != b.skipped
        or a.failures.keys() != b.failures.keys()
        or set(a.unavailable) != set(b.unavailable)
    ):
        return "unstable"
    if a.unavailable:
        return "unavailable"
    return "failing" if a.failures else "green"


def evaluate(d: Design, w: Window) -> dict[str, object]:
    policies = validate(d, w)
    results: list[Cell] = []
    statuses = Counter(classification(obs) for obs in w.changes)
    first: list[int] = []
    for obs in w.changes:
        if classification(obs) == "failing":
            first.extend(min(run.failures.values()) for run in obs.runs)
    projects = sorted({c.project for c in d.changes})
    for group in [None, *projects]:
        pairs = [
            (c, o)
            for c, o in zip(d.changes, w.changes, strict=True)
            if group is None or c.project == group
        ]
        eligible = [(c, o.runs[0]) for c, o in pairs if classification(o) == "failing"]
        for budget in d.budgets:
            for policy in policies:
                lost: list[str] = []
                missed: list[str] = []
                for change, run in eligible:
                    selected = set(change.choices[policy][:budget])
                    previous = set(change.choices[d.baseline][:budget])
                    if not selected.intersection(run.failures):
                        missed.append(f"{change.project}/{change.head}")
                    lost.extend(
                        f"{change.project}/{change.head}/{node}"
                        for node in sorted((previous - selected).intersection(run.failures))
                    )
                stable = len(eligible)
                hits = stable - len(missed)
                lower = lower_percent(hits, stable)
                # Every cohort needs signal. Empty and unreliable cohorts cannot clear.
                clears = (
                    lower is not None
                    and lower >= d.threshold_percent
                    and not lost
                    and all(classification(o) in {"failing", "green"} for _, o in pairs)
                )
                results.append(
                    Cell(
                        project=group or "*",
                        policy=policy,
                        budget=budget,
                        changes=len(pairs),
                        proposed=sum(bool(c.choices[policy]) for c, _ in pairs),
                        selected=sum(len(c.choices[policy][:budget]) for c, _ in pairs),
                        detected=hits,
                        stable=stable,
                        lower_percent=lower,
                        missed_changes=missed,
                        lost=lost,
                        clears=clears,
                    )
                )
    reasons: list[str] = []
    if w.kind != "prospective" or not d.prospective:
        reasons.append("retrospective evidence")
    if len(d.changes) < d.minimum_changes:
        reasons.append("too few changes")
    if statuses["failing"] < d.minimum_failures:
        reasons.append("too few stable failures")
    if any(statuses[s] for s in ("unstable", "incomplete", "unavailable")):
        reasons.append("incomplete or unstable evidence")
    passing = [
        f"{p}@{b}"
        for p in policies
        if p != d.baseline
        for b in d.budgets
        if not reasons and all(c.clears for c in results if c.policy == p and c.budget == b)
    ]
    return {
        "kind": w.kind,
        "eligible_for_review": passing,
        "keep_full_suite": True,
        "reasons": reasons or ([] if passing else ["cohort threshold or lost failure"]),
        "status": dict(statuses),
        "reference_worker_us": sum(r.elapsed_us for o in w.changes for r in o.runs),
        "reference_first_failure_median_us": median(first) if first else None,
        "cells": [c.model_dump() for c in results],
    }


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="codetrials review-window",
        description="Check repeated reference outcomes against a pinned selection design.",
    )
    parser.add_argument("design", type=Path)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--sha256", required=True, help="Expected design SHA-256")
    args = parser.parse_args(argv)
    try:
        raw = Path(args.design).read_bytes()
        if digest(raw) != args.sha256:
            raise ValueError("Design does not match expected SHA-256")
        design = parse(Design, raw)
        window = parse(Window, Path(args.observations).read_bytes())
        if window.design != args.sha256:
            raise ValueError("Observations use a different design")
        result = evaluate(design, window)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if not result["eligible_for_review"]:
        raise SystemExit(1)
