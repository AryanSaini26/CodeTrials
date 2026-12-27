"""Run the full Stratum to CodeTrials handoff locally, with outputs outside the checkout."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(*args: str, output: Path | None = None) -> int:
    command = [sys.executable, "-m", "codetrials.entry", *args]
    if output:
        with output.open("xb") as stream:
            return subprocess.call(command, stdout=stream)
    return subprocess.call(command, stdout=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection")
    parser.add_argument("output", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--configuration", required=True)
    parser.add_argument("--shards", default="1")
    parser.add_argument("--attempts", default="1")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.is_relative_to(Path.cwd()) or out.exists():
        parser.error("Use a new output directory outside the reviewed checkout")
    out.mkdir(parents=True)
    collection = out / "collection.json"
    expected = out / "expected.json"
    if run("collect-tests", "--commit", args.commit, output=collection):
        return 2
    if run(
        "plan-jobs",
        args.selection,
        str(collection),
        "--commit",
        args.commit,
        "--run",
        args.run,
        "--configuration",
        args.configuration,
        "--attempts",
        args.attempts,
        "--shards",
        args.shards,
        output=expected,
    ):
        return 2
    # Preserve all attempts and finish the full suite, including after an early failure.
    for job in json.loads(expected.read_bytes())["jobs"]:
        run("run-job", str(expected), job, "--out", str(out))
    report = out / "review.json"
    status = run(
        "verify-jobs",
        str(expected),
        *map(str, out.glob("*.receipt.json")),
        "--commit",
        args.commit,
        output=report,
    )
    print(report.read_text(), end="")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
