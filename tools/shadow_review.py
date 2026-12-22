"""Independent, non-blocking contract probe for the paired review command."""

import argparse
import itertools
import json
import os
import time
from pathlib import Path

from codetrials.advisory import Observation, summarize
from codetrials.paired_review import Record, compare

STATES = ("passed", "standard_failed", "failed", "absent", "incomplete")


def check(number, states, subject=compare):
    before, after = states[:2], states[2:]
    # Define the decision table independently of the implementation.
    transitions = list(zip(before, after, strict=True))
    losses = [str(i) for i, (a, b) in enumerate(transitions) if a == "passed" and b != a]
    expected = {
        "net": after.count("passed") - before.count("passed"),
        "lost_pass": losses,
        "gained_pass": [str(i) for i, (a, b) in enumerate(transitions) if b == "passed" and a != b],
        "observed_regressions": [i for i in losses if after[int(i)] in STATES[1:3]],
        "incomplete_either": [str(i) for i, pair in enumerate(transitions) if "incomplete" in pair],
    }

    def records(statuses):
        return [Record(case=str(i), suite="shadow-v1", status=s) for i, s in enumerate(statuses)]

    result = subject(records(before), records(after)[::-1])
    actual = {k: result.get(k) for k in expected}
    if actual != expected:
        return dict(
            case=number,
            before=before,
            after=after,
            expected=expected,
            actual=actual,
            replay=f"uv run --frozen python tools/shadow_review.py --case {number}",
        )
    return None


def exercise(case=None, subject=compare):
    failures = []
    checked = 0
    for i, states in enumerate(itertools.product(STATES, repeat=4)):
        if case is not None and case != i:
            continue
        checked += 1
        failure = check(i, states, subject)
        if failure:
            failures.append(failure)
    if not checked:
        raise ValueError("case must be in 0..624")
    return checked, failures


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--case", type=int)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    start = time.monotonic_ns()
    normal = os.environ.get("NORMAL_CI", "local")
    checked, failures, missing = 0, [], []
    try:
        checked, failures = exercise(args.case)
    except Exception as exc:
        if args.case is not None:
            raise
        missing.append(type(exc).__name__)
    elapsed = (time.monotonic_ns() - start) // 1_000_000
    verdict = "unknown" if missing else "flag" if failures else "pass"
    row = Observation(
        case=os.environ.get("REVISION", "local"),
        verdict=verdict,
        regression=None,
        decision_changed=None,
        extra_ms=elapsed,
    )
    report = dict(
        normal_ci=normal,
        observation=row.model_dump(),
        checked=checked,
        mismatches=len(failures),
        first=failures[0] if failures else None,
        missing=[*missing, "independent label", "review decision", "reproduction outcome"],
    )
    print(json.dumps(report, indent=2))
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary).open("a") as out:
            print("### Paired review · advisory only", file=out)
            print(
                f"Normal CI **{normal}** · {verdict} · {checked} inputs · "
                f"{len(failures)} mismatches · {elapsed} ms probe time",
                file=out,
            )
            print(
                "Independent review pending. See the shadow artifact for missing evidence.",
                file=out,
            )
            if failures:
                print("\n~~~json\n" + json.dumps(failures[0], indent=2) + "\n~~~", file=out)


def aggregate(files):
    """Keep missing labels separate and exclude local and single-case runs."""
    reports = [json.loads(f.read_text()) for f in files]
    rows = [Observation.model_validate(r["observation"]) for r in reports]
    if any(
        row.case == "local"
        or r["normal_ci"] not in {"success", "failure", "cancelled", "skipped"}
        or (row.verdict != "unknown" and r["checked"] != 625)
        for row, r in zip(rows, reports, strict=True)
    ):
        raise ValueError("expected complete CI artifacts")
    summary = summarize(rows)
    for field in ("reproduced", "ci_job_ms"):
        for report in reports:
            value = report.get(field)
            if value is None:
                continue
            if field == "reproduced" and type(value) is not bool:
                raise ValueError("expected reproduction boolean")
            if field == "ci_job_ms" and (type(value) is not int or value < 0):
                raise ValueError("expected nonnegative duration")
    summary["reproduction_attempts"] = sum(r.get("reproduced") is not None for r in reports)
    summary["reproduced"] = sum(r.get("reproduced") is True for r in reports)
    summary["jobs_timed"] = sum(r.get("ci_job_ms") is not None for r in reports)
    summary["ci_job_ms"] = sum(r.get("ci_job_ms") or 0 for r in reports)
    summary["normal_ci_failed"] = sum(r["normal_ci"] == "failure" for r in reports)
    return summary


if __name__ == "__main__":
    main()
