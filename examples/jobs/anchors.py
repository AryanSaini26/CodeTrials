"""Recheck one trusted Stratum insertion experiment using two independently scheduled job sets."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Folder with decisions.json and repo/")
    parser.add_argument("line", type=int, help="Insertion line in the parent revision")
    parser.add_argument("output", type=Path, help="New directory for the checkout and evidence")
    args = parser.parse_args()
    project = args.project.resolve()
    plans = json.loads((project / "decisions.json").read_bytes())
    case = next((case for case in plans["cases"] if case["line"] == args.line), None)
    if case is None:
        parser.error("No insertion at the requested line")
    out = args.output.resolve()
    out.mkdir(parents=True)
    repo = out / "source"
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COV_CORE_", "COVERAGE_", "PYTEST_", "GIT_"))
        and k not in {"PYTHONPATH", "JMESPATH_TEST"}
    }
    env.update(
        PYTHONHASHSEED="0",
        PYTEST_ADDOPTS=shlex.join(plans["tests"]),
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    subprocess.run(
        ["git", "clone", "-q", "--no-checkout", project / "repo", repo], env=env, check=True
    )
    parent = plans["base"]
    head = case["head"]
    for label in ("base", "widest", "anchors"):
        revision = parent if label == "base" else head
        selectors = [] if label == "base" else case["selectors"][label]
        subprocess.run(
            ["git", "checkout", "-q", "--detach", revision], cwd=repo, env=env, check=True
        )
        selection = out / f"{label}.json"
        selection.write_text(
            json.dumps(
                {
                    "schema": "stratum.test-plan.v1",
                    "base": parent,
                    "head": revision,
                    "changed_tests": [],
                    "selectors": selectors,
                }
            )
        )
        args_run = [
            sys.executable,
            str(Path(__file__).with_name("run.py").resolve()),
            str(selection),
            str(out / label),
            "--commit",
            revision,
            "--run",
            label,
            "--configuration",
            plans["name"],
            "--attempts",
            "2",
        ]
        with (out / f"{label}.log").open("w") as log:
            run = subprocess.run(args_run, cwd=repo, env=env, stdout=log, stderr=log)
        if run.returncode not in (0, 1):
            raise RuntimeError(f"Could not record {label}. See {out / (label + '.log')}")
        inventory = json.loads((out / label / "collection.json").read_bytes())["nodeids"]
        if len(inventory) != plans["count"]:
            raise ValueError("Collected a different number of tests than the original experiment")
        if label == "base":
            expected = inventory
        elif inventory != expected:
            raise ValueError("Test IDs or collection order changed between revisions")

    command = [
        sys.executable,
        "-m",
        "codetrials.entry",
        "compare-selectors",
        str(out / "base"),
        str(out / "widest"),
        str(out / "anchors"),
        "--base",
        parent,
        "--commit",
        head,
        "--repo",
        str(repo),
        "--require-stable",
        "--max-early-tests",
        "1",
        "--fail-on-loss",
    ]
    result = subprocess.run(command, env=env, capture_output=True, text=True)
    (out / "comparison.json").write_text(result.stdout)
    print(result.stderr, end="", file=sys.stderr)
    print(result.stdout, end="")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
