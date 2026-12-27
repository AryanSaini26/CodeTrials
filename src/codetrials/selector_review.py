"""Compare two test shortlists against one baseline and two independent full runs."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from codetrials.job_comparison import Run, attempt_state, changed_files, read_run
from codetrials.job_evidence import Plan


@dataclass(frozen=True)
class Policy:
    fail_on_loss: bool = False
    require_stable: bool = False
    require_signal: bool = False
    max_early_tests: int | None = None


REPORT_ONLY = Policy()


def validate_controls(base: Plan, control: Plan, trial: Plan, repo: Path | None) -> set[str]:
    if control.run == trial.run:
        raise ValueError("Expected distinct control and trial run IDs")
    if control.inventory != trial.inventory:
        raise ValueError("Candidate commits, ordered test collections or runtimes differ")
    if control.attempts < 2:
        raise ValueError("Use at least two attempts in every run")
    if control.selection.changed_tests != trial.selection.changed_tests:
        raise ValueError("Candidate changed-test lists differ")
    # Both must name the same baseline, runtime, configuration, shards and attempts.
    # The ordered candidate inventories above already pin the two heads together.
    changed_files(base, trial, None)
    return changed_files(base, control, repo)


def _summary(run: Run, hits: int, total: int) -> dict[str, object]:
    selected = sum(batch == "early" for batch, _ in run.review.history)
    return {
        **run.summary(),
        "selected_tests": selected,
        "early_executions": selected * run.plan.attempts,
        "early_job_ms": run.review.early_job_ms,
        "caught": hits,
        "recall": hits / total if total else None,
    }


def evaluate(
    base: Run, control: Run, trial: Run, policy: Policy = REPORT_ONLY, repo: Path | None = None
) -> dict[str, object]:
    changed = validate_controls(base.plan, control.plan, trial.plan, repo)
    if policy.max_early_tests is not None and policy.max_early_tests < 0:
        raise ValueError("Expected a nonnegative early test budget")

    gained: list[str] = []
    lost: list[str] = []
    both: list[str] = []
    neither: list[str] = []
    excluded: Counter[str] = Counter()
    unstable: list[str] = []
    findings: list[dict[str, object]] = []
    nodes = set(base.plan.inventory.nodeids) | set(trial.plan.inventory.nodeids)
    for node in sorted(nodes):
        parent = base.attempts("full", node)
        left, right = control.attempts("full", node), trial.attempts("full", node)
        old, new = control.attempts("early", node), trial.attempts("early", node)
        before, after = attempt_state(parent), attempt_state(left)
        issues: list[str] = []
        if "mixed" in (before, after, attempt_state(right)):
            issues.append("mixed_full_attempts")
        if left != right:
            issues.append("full_disagreement")
        for side, early, full in (("control", old, left), ("trial", new, right)):
            if early and early != full:
                issues.append(side + "_early_disagreement")
        if issues:
            unstable.append(node)

        # One denominator for both selectors. A selection difference never determines
        # whether a full-suite failure qualifies for scoring.
        if not parent:
            reason = "added"
        elif not left:
            reason = "removed"
        elif node.partition("::")[0] in changed:
            reason = "edited"
        elif left != right:
            reason = "full_disagreement"
        elif before != "passed":
            reason = "baseline_" + before
        elif after != "failed":
            reason = "candidate_" + after
        else:
            reason = ""

        if reason:
            excluded[reason] += 1
            if reason == "candidate_passed" and not issues:
                continue
            verdict = reason
        else:
            old_hit, new_hit = attempt_state(old) == "failed", attempt_state(new) == "failed"
            if old_hit and new_hit:
                both.append(node)
                verdict = "both"
            elif old_hit:
                lost.append(node)
                verdict = "lost"
            elif new_hit:
                gained.append(node)
                verdict = "gained"
            else:
                neither.append(node)
                verdict = "neither"
        findings.append(
            {
                "nodeid": node,
                "verdict": verdict,
                "scored": not reason,
                "issues": issues,
                "baseline": parent,
                "control_full": left,
                "trial_full": right,
                "control_early": old,
                "trial_early": new,
            }
        )

    total = len(gained) + len(lost) + len(both) + len(neither)
    blocked: list[str] = []
    if policy.fail_on_loss and lost:
        blocked.append("lost_detection")
    if policy.require_stable and unstable:
        blocked.append("inconsistent_outcomes")
    if policy.require_signal and not total:
        blocked.append("no_comparable_failures")
    if policy.max_early_tests is not None:
        selected = sum(batch == "early" for batch, _ in trial.review.history)
        if selected > policy.max_early_tests:
            blocked.append("early_test_budget")
    return {
        "status": "blocked" if blocked else "reported",
        "blocked_by": blocked,
        "configuration": trial.plan.configuration,
        "attempts": trial.plan.attempts,
        "shards": trial.plan.shards,
        "test_file_evidence": "selection_and_git" if repo is not None else "selection",
        "baseline": base.summary(),
        "control": _summary(control, len(both) + len(lost), total),
        "trial": _summary(trial, len(both) + len(gained), total),
        "comparison": {
            "eligible_failures": total,
            "gained": gained,
            "lost": lost,
            "both": both,
            "neither": neither,
            "excluded": dict(sorted(excluded.items())),
            "unstable": unstable,
        },
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="codetrials compare-selectors", description=__doc__)
    parser.add_argument("baseline", type=Path, help="Verified jobs on the original commit")
    parser.add_argument("control", type=Path, help="Original shortlist on the candidate")
    parser.add_argument("trial", type=Path, help="Proposed shortlist on the same candidate")
    parser.add_argument("--base", required=True, help="Baseline commit ID")
    parser.add_argument("--commit", required=True, help="Reviewed commit ID")
    parser.add_argument("--repo", type=Path, help="Also check changed paths in local Git history")
    parser.add_argument("--fail-on-loss", action="store_true", help="Block any lost detection")
    parser.add_argument("--require-stable", action="store_true", help="Block inconsistent outcomes")
    parser.add_argument("--require-signal", action="store_true", help="Require a scoreable failure")
    parser.add_argument("--max-early-tests", type=int, help="Maximum trial test IDs before retries")
    args = parser.parse_args(argv)
    try:
        report = evaluate(
            read_run(args.baseline, args.base),
            read_run(args.control, args.commit),
            read_run(args.trial, args.commit),
            Policy(
                args.fail_on_loss, args.require_stable, args.require_signal, args.max_early_tests
            ),
            args.repo,
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"status": "invalid", "problems": [str(exc)]}, indent=2))
        raise SystemExit(2) from exc
    print(json.dumps(report, indent=2))
    if report["blocked_by"]:
        raise SystemExit(1)
