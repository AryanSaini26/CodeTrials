"""Recheck two complete job directories before attributing changes to test IDs."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from codetrials.job_evidence import (
    Batch,
    JobReview,
    Outcome,
    Plan,
    digest,
    inspect_jobs,
    read_matrix,
)


@dataclass(frozen=True)
class Run:
    plan: Plan
    expected_hash: str
    review: JobReview

    def attempts(self, batch: Batch, node: str) -> list[Outcome]:
        values = self.review.history.get((batch, node), {})
        return [values[i] for i in sorted(values)]

    def summary(self) -> dict[str, object]:
        canonical = json.dumps(self.review.result_hashes, sort_keys=True, separators=(",", ":"))
        full = [self.attempts("full", node) for node in self.plan.inventory.nodeids]
        return {
            "run": self.plan.run,
            "commit": self.plan.selection.head,
            "status": self.review.report["status"],
            "jobs": len(self.review.result_hashes),
            "clean_passes": sum(attempt_state(row) == "passed" for row in full),
            "final_passes": sum(row[-1] == "passed" for row in full),
            "tests": len(self.plan.inventory.nodeids),
            "expected_sha256": self.expected_hash,
            "results_sha256": digest(canonical.encode()),
        }


def read_run(directory: Path, commit: str) -> Run:
    matrix, expected_hash = read_matrix(directory / "expected.json", commit)
    review = inspect_jobs(matrix, expected_hash, list(directory.glob("*.receipt.json")))
    if review.report["problems"]:
        raise ValueError(f"Invalid job evidence in {directory.name}. {review.report['problems']}")
    extras = sorted(
        path.name
        for path in directory.glob("*.result.json")
        if path.name.removesuffix(".result.json") not in matrix.jobs
    )
    if extras:
        raise ValueError(f"Unexpected results in {directory.name}. {extras}")
    return Run(matrix.plan, expected_hash, review)


def changed_files(before: Plan, after: Plan, repo: Path | None) -> set[str]:
    if before.selection.head == after.selection.head:
        raise ValueError("Expected two distinct commits")
    if before.selection.head != after.selection.base:
        raise ValueError("Candidate selection was made against a different base")
    if before.run == after.run:
        raise ValueError("Expected distinct baseline and candidate run IDs")
    if before.configuration != after.configuration:
        raise ValueError("Configuration labels differ")
    left = before.inventory.runtime.model_dump(exclude={"commit"})
    right = after.inventory.runtime.model_dump(exclude={"commit"})
    if left != right:
        raise ValueError("Python, pytest, platform or machine differs")
    if (before.attempts, before.shards) != (after.attempts, after.shards):
        raise ValueError("Expected the same shard and attempt counts")

    changed = set(after.selection.changed_tests)
    if repo is not None:
        paths = subprocess.check_output(
            [
                "git",
                "diff",
                "--name-only",
                "--no-renames",
                "--no-ext-diff",
                "--no-textconv",
                "-z",
                before.selection.head,
                after.selection.head,
                "--",
            ],
            cwd=repo,
            stderr=subprocess.PIPE,
        )
        changed.update(item.decode() for item in paths.split(b"\0") if item)
    return changed


def attempt_state(attempts: list[Outcome]) -> str:
    if not attempts:
        return "absent"
    return attempts[0] if len(set(attempts)) == 1 else "mixed"


def _classify(left: str, right: str, changed: bool) -> str:
    if left == "absent":
        return "added"
    if right == "absent":
        return "removed"
    if changed:
        return "changed_test"
    if "mixed" in (left, right):
        return "mixed"
    if "skipped" in (left, right):
        return "skipped"
    if left == right:
        return {"passed": "kept_pass", "failed": "existing_failure", "error": "existing_error"}[
            left
        ]
    if left == "passed":
        return "new_failure" if right == "failed" else "new_error"
    if right == "passed":
        return "resolved_failure" if left == "failed" else "resolved_error"
    return "failure_kind_changed"


@dataclass(frozen=True)
class Policy:
    fail_on_regression: bool = False
    fail_on_loss: bool = False
    require_same_tests: bool = False
    require_clean: bool = False
    fail_on_unattributed: bool = False


REPORT_ONLY = Policy()


def compare(
    base: Run, head: Run, policy: Policy = REPORT_ONLY, repo: Path | None = None
) -> dict[str, object]:
    changed = changed_files(base.plan, head.plan, repo)
    nodes = set(base.plan.inventory.nodeids) | set(head.plan.inventory.nodeids)
    findings: list[dict[str, object]] = []
    counts: Counter[str] = Counter()
    losses: list[str] = []
    new_failures: list[str] = []
    unattributed: list[str] = []
    recovered: list[str] = []
    existing_early: list[str] = []
    caught: list[str] = []
    missed: list[str] = []
    not_selected: list[str] = []
    for node in sorted(nodes):
        old = base.attempts("full", node)
        new = head.attempts("full", node)
        early = head.attempts("early", node)
        left, right = attempt_state(old), attempt_state(new)
        kind = _classify(left, right, node.partition("::")[0] in changed)
        counts[kind] += 1
        if left == "passed" and right != "passed":
            losses.append(node)
        if new and new[-1] == "passed" and any(x in ("failed", "error") for x in new):
            recovered.append(node)
        if kind == "existing_failure" and "failed" in early:
            existing_early.append(node)
        if right == "failed" and kind not in ("existing_failure", "new_failure"):
            unattributed.append(node)
        if kind == "new_failure":
            new_failures.append(node)
            # A setup error, skip or failure that disappears on retry is not a stable hit.
            if attempt_state(early) == "failed":
                caught.append(node)
            else:
                missed.append(node)
                if not early:
                    not_selected.append(node)
        if kind != "kept_pass" or attempt_state(early) not in ("passed", "absent"):
            findings.append(
                {"nodeid": node, "change": kind, "base": old, "candidate": new, "early": early}
            )

    blocked: list[str] = []
    if policy.fail_on_regression and new_failures:
        blocked.append("regression")
    if policy.fail_on_unattributed and unattributed:
        blocked.append("unattributed_failure")
    if policy.fail_on_loss and losses:
        blocked.append("lost_clean_pass")
    if policy.require_same_tests and (counts["added"] or counts["removed"]):
        blocked.append("test_set_changed")
    if policy.require_clean and (counts["removed"] or head.review.report["status"] != "passed"):
        blocked.append("not_clean")
    return {
        "status": "blocked" if blocked else "reported",
        "blocked_by": blocked,
        "base": base.summary(),
        "candidate": head.summary(),
        "configuration": head.plan.configuration,
        "attempts": head.plan.attempts,
        "shards": head.plan.shards,
        "test_file_evidence": "selection_and_git" if repo is not None else "selection",
        "counts": dict(sorted(counts.items())),
        "lost_clean_passes": losses,
        "new_failures": new_failures,
        **({"unattributed_failures": unattributed} if unattributed else {}),
        "candidate_recovered": recovered,
        "early": {
            "existing_failures_seen": existing_early,
            "caught_new_failures": caught,
            "missed_new_failures": missed,
            "not_selected_new_failures": not_selected,
        },
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="codetrials compare-jobs", description=__doc__)
    parser.add_argument(
        "baseline", type=Path, help="Directory with expected.json and raw job pairs"
    )
    parser.add_argument(
        "candidate", type=Path, help="Directory with expected.json and raw job pairs"
    )
    parser.add_argument("--base", required=True, help="Full baseline commit")
    parser.add_argument("--commit", required=True, help="Full reviewed commit")
    parser.add_argument(
        "--repo", type=Path, help="Also check changed test paths in local Git history"
    )
    parser.add_argument(
        "--fail-on-regression", action="store_true", help="Block new stable failures"
    )
    parser.add_argument(
        "--fail-on-unattributed",
        action="store_true",
        help="Block stable failures without a comparable pass or failure on the baseline",
    )
    parser.add_argument("--fail-on-loss", action="store_true", help="Block any lost clean pass")
    parser.add_argument("--require-same-tests", action="store_true", help="Block test ID churn")
    parser.add_argument(
        "--require-clean", action="store_true", help="Block non-clean jobs or removals"
    )
    args = parser.parse_args(argv)
    policy = Policy(
        fail_on_regression=args.fail_on_regression,
        fail_on_loss=args.fail_on_loss,
        require_same_tests=args.require_same_tests,
        require_clean=args.require_clean,
        fail_on_unattributed=args.fail_on_unattributed,
    )
    try:
        base, head = read_run(args.baseline, args.base), read_run(args.candidate, args.commit)
        report = compare(base, head, policy, args.repo)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"status": "invalid", "problems": [str(exc)]}, indent=2))
        raise SystemExit(2) from exc
    print(json.dumps(report, indent=2))
    if report["blocked_by"]:
        raise SystemExit(1)
