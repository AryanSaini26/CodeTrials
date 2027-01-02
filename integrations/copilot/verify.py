"""Run both installed-style entry points in isolation on synthetic inputs."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"
REPO = ROOT.parents[1]
JUNIT = SKILLS / "compare-junit/scripts"
TRACE = SKILLS / "trace-python-failure/scripts"
assert (JUNIT / "junit_review.py").read_bytes() == (
    REPO / "src/codetrials/junit_review.py"
).read_bytes()


def invoke(script, args, cwd, status):
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-S", str(script), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=30,
    )
    assert proc.returncode == status, (proc.returncode, proc.stderr)
    assert "SENSITIVE" not in proc.stdout + proc.stderr
    return json.loads(proc.stdout) if status != 2 else None


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "junit_review.py").write_text("raise RuntimeError('unexpected local import')")
    first = '<testcase classname="SENSITIVE" name="one"/>'
    second = '<testcase classname="SENSITIVE" name="two"/>'
    replacement = '<testcase classname="SENSITIVE" name="three"/>'

    def report(body):
        return f'<testsuite tests="2">{first}{body}</testsuite>'

    (root / "before.xml").write_text(report(second))
    for body, status, expected in [
        (second, 0, (0, 0, 0)),
        (replacement, 1, (1, 1, 1)),
        (second.replace("/>", "><skipped/></testcase>"), 1, (1, 0, 0)),
        (second.replace("/>", "><failure/></testcase>"), 1, (1, 0, 0)),
        (first, 2, None),
        ("", 2, None),
    ]:
        (root / "after.xml").write_text(report(body))
        result = invoke(
            JUNIT / "compare.py",
            [
                "--counts-only",
                "--require-same-tests",
                "--fail-on-loss",
                "--",
                "before.xml",
                "after.xml",
            ],
            root,
            status,
        )
        if expected:
            assert "findings" not in result
            assert (
                result["lost_clean_passes"],
                result["added_tests"],
                result["removed_tests"],
            ) == expected
    (root / "trace.txt").write_text("ValueError at src/codetrials/junit_review.py:38")
    evidence = invoke(
        TRACE / "trace.py",
        ["--file", "trace.txt", "--repo", str(REPO), "--json", "--limit", "3", "--bytes", "3000"],
        root,
        0,
    )
    assert evidence["last_local_path"] == "src/codetrials/junit_review.py"
    assert evidence["leads"][0]["path"] == evidence["last_local_path"]
    print("Six comparisons passed. Stratum localized the fixture at", evidence["commit"])
