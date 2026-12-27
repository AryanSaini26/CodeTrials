"""Emit counts from this invocation only. No comment credentials or previous run needed."""

import os
import sys
from pathlib import Path
from uuid import uuid4

from codetrials.commands.shared import resolve_sandbox
from codetrials.config import load_suite
from codetrials.orchestrator import RunOrchestrator
from codetrials.paired_review import read_pair
from codetrials.planner import build_plan


def evaluate() -> tuple[str, str, str]:
    suite = os.getenv("CT_SUITE")
    before, after = os.getenv("CT_BASELINE"), os.getenv("CT_CANDIDATE")
    manifest = os.getenv("CT_MANIFEST")
    if before and after and not suite:
        diff = read_pair(Path(before), Path(after), Path(manifest) if manifest else None)
        regressions = len(diff["observed_regressions"])
        unknown = len(set(diff["incomplete_either"]) | set(diff["absent_either"]))
        verdict = "block" if regressions else "warn" if unknown else "pass"
        detail = f"{diff['tasks']} paired tasks, {regressions} regressions, {unknown} incomplete"
        if manifest:
            losses, total = len(diff["repository_losses"]), len(diff["repositories"])
            detail += f", {losses}/{total} repositories lost net passes"
        return verdict, detail, f"review-{uuid4().hex[:12]}"
    if not suite or before or after or manifest:
        raise ValueError("Supply either a suite or a baseline and candidate pair")
    path = Path(suite).resolve()
    config = load_suite(path)
    parallel = int(os.getenv("CT_PARALLEL", "1"))
    if not 1 <= parallel <= 64:
        raise ValueError("Expected 1-64 workers")
    plan = build_plan(config, suite_path=path, attempts_override=int(os.getenv("CT_ATTEMPTS", "3")))
    result = RunOrchestrator().execute(
        plan,
        suite_name=config.name,
        suite_path=path,
        parallel=parallel,
        sandbox=resolve_sandbox(config, os.getenv("CT_SANDBOX") or None),
    )
    passes = sum(run.status == "passed" for run in result.runs)
    verdict = {"passed": "pass", "failed": "block", "blocked": "block", "error": "error"}
    return verdict[result.status], f"{passes}/{len(plan)} attempts passed", result.suite_run_id


if __name__ == "__main__":
    try:
        verdict, detail, identifier = evaluate()
    except Exception as error:
        print(f"CodeTrials could not evaluate the inputs ({type(error).__name__})", file=sys.stderr)
        verdict, detail, identifier = "error", "Check setup and input files", "unavailable"
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        print("### CodeTrials\n\n| Verdict | Evidence | Run |\n|---|---|---|", file=summary)
        print(f"| {verdict} | {detail} | {identifier} |", file=summary)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"verdict={verdict}\nrun_id={identifier}", file=output)
    sys.exit({"pass": 0, "warn": 0, "block": 1, "error": 2}[verdict])
