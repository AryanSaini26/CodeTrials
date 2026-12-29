"""Local branch comparison with a small review note and an auditable report."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from pydantic import ValidationError

from codetrials.pair.plan import Plan, digest, load
from codetrials.pair.runner import Result, replay


def markdown(plan: Plan, results: dict[str, Result]) -> str:
    total = len(plan.cases)
    lines = [
        "# Paired review",
        "",
        f"{total} distinct inputs, {plan.repeats} planned runs per revision. "
        f"Absolute tolerance {plan.tolerance:g}.",
        "",
        "| Revision | Status | Correct inputs | First difference |",
        "| --- | --- | --- | --- |",
    ]
    for name, result in results.items():
        passed = result.correct(total)
        count = f"{passed}/{total}" if passed is not None else "—"
        reason = result.detail or "—"
        if result.status == "mismatch":
            case = next(iter(result.mismatches))
            reason = f"`{case}` at `{result.mismatches[case][0]}`"
        lines.append(f"| {name} | {result.status} | {count} | {reason} |")

    if all(r.status in ("passed", "mismatch") for r in results.values()):
        needs_both = [
            case.id
            for case in plan.cases
            if all(case.id in results[k].mismatches for k in ("base", "a", "b"))
            and case.id not in results["both"].mismatches
        ]
        if needs_both:
            lines += [
                "",
                "Only the combined tree met every expectation for "
                + ", ".join(f"`{k}`" for k in needs_both)
                + ".",
            ]
    lines += [
        "",
        f"Base `{plan.base}`  ",
        f"A `{plan.a}`  ",
        f"B `{plan.b}`  ",
        f"Plan SHA-256 `{digest(plan)}`",
        "",
    ]
    return "\n".join(lines)


def report(plan: Plan, results: dict[str, Result]) -> str:
    return (
        json.dumps(
            {
                "version": "codetrials.pair.report.v1",
                "plan": plan.model_dump(),
                "plan_sha256": digest(plan),
                "revisions": {
                    key: {
                        "tree": result.tree,
                        "status": result.status,
                        "detail": result.detail,
                        "correct": result.correct(len(plan.cases)),
                        "differences": result.mismatches,
                        "attempts": [[x.model_dump() for x in run] for run in result.attempts],
                    }
                    for key, result in results.items()
                },
            },
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    )


def main(args: list[str]) -> None:
    cli = argparse.ArgumentParser(
        prog="codetrials replay-pair",
        description="Run a reviewed observation plan on four local Git trees.",
    )
    cli.add_argument("plan", type=Path)
    cli.add_argument("--repo", type=Path, required=True, help="local Git checkout")
    cli.add_argument("--out", type=Path, required=True, help="new report directory")
    cli.add_argument(
        "--timeout", type=float, default=60, help="seconds per build or run, up to 600"
    )
    cli.add_argument(
        "--trust-local-code",
        action="store_true",
        help="allow unsandboxed execution of this plan and all four trees",
    )
    opt = cli.parse_args(args)
    if not opt.trust_local_code:
        cli.error("Review the plan, probes and all revisions before passing --trust-local-code")
    if not 0 < opt.timeout <= 600:
        cli.error("Use a positive timeout of at most 600 seconds")
    try:
        plan, files = load(opt.plan)
        if opt.out.exists():
            cli.error("--out must be a new directory")
        results = replay(opt.repo, plan, files, opt.timeout)
        summary = markdown(plan, results)
        opt.out.mkdir(parents=True)
        (opt.out / "report.json").write_text(report(plan, results), encoding="utf-8")
        (opt.out / "review.md").write_text(summary, encoding="utf-8")
        print(summary, end="")
    except ValidationError:
        cli.error("Invalid plan schema. Check the example and pinned commit IDs.")
    except (OSError, RecursionError, OverflowError, subprocess.TimeoutExpired):
        cli.error("Could not prepare the repository, read the plan or create the reports")
    except ValueError as exc:
        cli.error(str(exc) if type(exc) is ValueError else "Invalid plan or Git output")
    if any(r.status not in ("passed", "mismatch") for r in results.values()):
        raise SystemExit(2)
    if results["both"].status == "mismatch":
        raise SystemExit(1)
