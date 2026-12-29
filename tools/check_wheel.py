"""Smoke-test the actual wheel with dependencies but no editable source paths."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    (wheel,) = Path(sys.argv[1]).glob("codetrials-*.whl")
    with ZipFile(wheel) as package:
        modules = [name for name in package.namelist() if name.endswith(".py")]
    forbidden = (
        "codetrials/cli.py",
        "codetrials/transactions/",
        "codetrials/twin/",
        "codetrials/underwriting/",
        "codetrials_cloud/",
    )
    if any(path.startswith(forbidden) for path in modules):
        raise ValueError("Development commands leaked into the release")
    with tempfile.TemporaryDirectory() as temp:
        env = {**os.environ, "PYTHONPATH": ""}

        def run(*args: str) -> str:
            return subprocess.check_output(
                [sys.executable, "-m", "codetrials.entry", *args], cwd=temp, env=env, text=True
            )

        decisions = root / "examples/compare"
        comparison = json.loads(run("compare-fixes", str(decisions / "retrieval.json"), "--json"))
        if comparison["witness"] != "mrr" or comparison["differences"] != 2:
            raise ValueError("The installed comparison command missed the disagreement")
        sample = root / "examples/review"
        if "Suite is valid" not in run(
            "validate", str(root / "examples/suites/multi-agent-suite.yaml")
        ):
            raise ValueError("Suite validation failed")
        tools = root / "examples/agent-check"
        contract = json.loads(
            run(
                "agent-check",
                str(tools / "expenses.json"),
                "--old",
                str(tools / "drop_null.py"),
                "--new",
                str(tools / "preserve.py"),
                "--json",
            )
        )
        if contract["requests"][0]["status"] != "repaired":
            raise ValueError("Missing repaired agent request")
        sample_jobs = root / "examples/rollback"
        rehearsal = json.loads(
            run(
                "rollback",
                str(sample_jobs / "priority.json"),
                "--old",
                str(sample_jobs / "preserving_job.py"),
                "--new",
                str(sample_jobs / "new_job.py"),
                "--json",
            )
        )
        if rehearsal["status"] != "passed" or len(rehearsal["routes"]) != 6:
            raise ValueError("The installed worker failed its retry check")
        review = json.loads(
            run(
                "review-pair",
                str(sample / "before.json"),
                str(sample / "after.json"),
                "--manifest",
                str(sample / "manifest.json"),
            )
        )
        if review["lost_pass"] != ["discount"]:
            raise ValueError("Missing regression")
        if review["repository_losses"] != ["store/coupons"]:
            raise ValueError("Missed a repository loss")
        junit = root / "examples/junit"
        delta = json.loads(run("review-junit", str(junit / "before.xml"), str(junit / "after.xml")))
        if delta["lost_clean_passes"] != 4 or delta["candidate_clean_on_baseline"] != 2:
            raise ValueError("Added tests masked a JUnit loss")
        xml = str(junit / "before.xml")
        pinned = json.loads(
            run("review-junit", xml, xml, "--manifest", str(junit / "manifest.json"))
        )
        if pinned["shared_tests"] != 6 or len(pinned["manifest_sha256"]) != 64:
            raise ValueError("Missing JUnit manifest evidence")
        jobs = root / "examples/jobs"
        matrix = json.loads(
            run(
                "plan-jobs",
                str(jobs / "selection.json"),
                str(jobs / "collection.json"),
                "--commit",
                "2" * 40,
                "--run",
                "wheel",
                "--configuration",
                "sample",
            )
        )
        if len(matrix["jobs"]["early-1-1"]["nodeids"]) != 3:
            raise ValueError("Incorrect job expansion")
        # A consumer can recheck offline without installing pytest in the release environment.
        (Path(temp) / "expected.json").write_text(json.dumps(matrix))
        for command in (("compare-jobs", ".", "."), ("compare-selectors", ".", ".", ".")):
            try:
                run(*command, "--base", "2" * 40, "--commit", "3" * 40)
            except subprocess.CalledProcessError as exc:
                invalid = json.loads(exc.output)
                if exc.returncode != 2 or "Missing jobs" not in invalid["problems"][0]:
                    raise ValueError("Missing jobs must invalidate the comparison") from exc
            else:
                raise ValueError("Compared an empty set of job receipts")
        # A missing or partial cohort cannot receive a rollout verdict.
        (Path(temp) / "rollout.json").write_text(
            '{"version":"codetrials.rollout.v1","changes":[],"expected_sha256":{}}'
        )
        try:
            run("review-rollout", "rollout.json", "--min-group-recall", "80")
        except subprocess.CalledProcessError as exc:
            if exc.returncode != 2 or json.loads(exc.output)["status"] != "invalid":
                raise ValueError("Expected invalid rollout evidence") from exc
        else:
            raise ValueError("Accepted a rollout with no changes")
        corpus = root / "benchmarks/official"
        audit = json.loads(
            run("audit-harness", str(corpus / "comparison.json"), str(corpus / "controls.csv"))
        )
        if audit["scored"] != 50 or audit["resolved"] != 43:
            raise ValueError("SWE-bench evidence changed")
        patch = Path(temp) / "sample.patch"
        patch.write_text("+return 0;")
        if json.loads(run("review-patch", str(patch)))["priority"] != "inspect":
            raise ValueError("Missed patch signal")
    print(f"Validated {len(modules)} Python files, {wheel.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
