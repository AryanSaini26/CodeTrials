"""Compare two equally sized shortlists that catch different regressions on the same patch."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TESTS = """from quote import checkout

def test_discount():
    assert checkout("discount") == 5

def test_tax():
    assert checkout("tax") == 7

def test_shipping():
    assert checkout("shipping") == 12

def test_goods():
    assert checkout("goods") == 100
"""


def build(out: Path) -> int:
    repo = out / "repo"
    out.mkdir(parents=True, exist_ok=False)
    repo.mkdir()
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COV_CORE_", "COVERAGE_", "PYTEST_", "GIT_"))
    }
    env.update(
        GIT_AUTHOR_NAME="Example",
        GIT_AUTHOR_EMAIL="example@example.org",
        GIT_COMMITTER_NAME="Example",
        GIT_COMMITTER_EMAIL="example@example.org",
        GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PYTHONDONTWRITEBYTECODE="1",
    )

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=repo, env=env, text=True).strip()

    def commit(label: str, discount: int, tax: int, shipping: int) -> str:
        values = dict(discount=discount, tax=tax, shipping=shipping, goods=100)
        (repo / "quote.py").write_text(f"def checkout(field):\n    return {values}[field]\n")
        git("add", "quote.py", "test_quote.py")
        git("-c", "commit.gpgsign=false", "commit", "-qm", label)
        return git("rev-parse", "HEAD")

    def record(label: str, revision: str, selectors: list[str]) -> None:
        path = out / f"{label}.json"
        path.write_text(
            json.dumps(
                {
                    "schema": "stratum.test-plan.v1",
                    "base": base,
                    "head": revision,
                    "changed_tests": [],
                    "selectors": [f"test_quote.py::test_{t}" for t in selectors],
                }
            )
        )
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("run.py").resolve()),
                str(path),
                str(out / label),
                "--commit",
                revision,
                "--run",
                label,
                "--configuration",
                "quote",
                "--attempts",
                "2",
            ],
            cwd=repo,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        if result.returncode != int(label != "base"):
            raise RuntimeError(f"Unexpected job result for {label}")

    git("init", "-q")
    (repo / "test_quote.py").write_text(TESTS)
    base = commit("original", 5, 7, 12)
    record("base", base, [])
    head = commit("changed rates", 6, 8, 13)
    record("control", head, ["shipping", "discount"])
    record("trial", head, ["shipping", "tax"])
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "codetrials.entry",
            "compare-selectors",
            str(out / "base"),
            str(out / "control"),
            str(out / "trial"),
            "--base",
            base,
            "--commit",
            head,
            "--repo",
            str(repo),
            "--fail-on-loss",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 1:
        raise RuntimeError(result.stderr or result.stdout)
    (out / "comparison.json").write_text(result.stdout)
    print(result.stdout, end="")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(build(Path(sys.argv[1]).resolve()))
