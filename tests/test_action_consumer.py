"""A clean consumer has Git and inputs, without a Python project or CodeTrials checkout."""

import json
import os
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

from tests.git_helpers import create_repository, git

ROOT = Path(__file__).resolve().parents[1]


def test_action_consumer(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "consumer")
    copyfile(ROOT / "examples/action/suite.yaml", root / "suite.yaml")
    (root / "answer.txt").write_text("0")
    git(root, "add", ".")
    git(root, "commit", "-m", "Add fixture")
    summary, output = tmp_path / "summary", tmp_path / "output"

    def run(expected: int, verdict: str, **inputs: str) -> str:
        env = {
            "PATH": os.environ["PATH"],
            "GITHUB_STEP_SUMMARY": str(summary),
            "GITHUB_OUTPUT": str(output),
            "CT_ATTEMPTS": "1",
            **inputs,
        }
        result = subprocess.run(
            [sys.executable, "-I", str(ROOT / "action/gate.py")],
            cwd=root,
            text=True,
            capture_output=True,
            env=env,
        )
        assert result.returncode == expected, result.stderr
        assert f"verdict={verdict}" in output.read_text().splitlines()[-2:]
        assert f"| {verdict} |" in summary.read_text().splitlines()[-1]
        return output.read_text().splitlines()[-1]

    first = run(0, "pass", CT_SUITE="suite.yaml")
    assert first.startswith("run_id=suite-")
    directory = root / ".codetrials" / "runs" / first.removeprefix("run_id=")
    report = json.loads((directory / "suite-report.json").read_text())
    assert report["matched_trials"][0]["verified_tasks"] == 1
    assert "pass^k" in (directory / "suite-report.html").read_text()
    assert first != run(0, "pass", CT_SUITE="suite.yaml")
    (root / "suite.yaml").write_text(
        (root / "suite.yaml").read_text().replace("write_text('42')", "write_text('21')")
    )
    git(root, "commit", "-am", "Regress the repair")
    run(1, "block", CT_SUITE="suite.yaml")
    run(2, "error", CT_SUITE="missing.yaml")
    args = {"CT_BASELINE": "base.json", "CT_CANDIDATE": "next.json"}
    for name, status, code, verdict in [
        ("base", "passed", 0, "pass"),
        ("next", "passed", 0, "pass"),
        ("next", "failed", 1, "block"),
        ("next", "incomplete", 0, "warn"),
        ("next", "absent", 0, "warn"),
    ]:
        (root / f"{name}.json").write_text(
            json.dumps([{"case": "fix", "suite": "sample", "status": status}])
        )
        if name == "next":
            run(code, verdict, **args)
    manifest = root / "manifest.json"
    task = {"case": "fix", "suite": "sample", "repository": "demo"}
    manifest.write_text(json.dumps([task]))
    run(0, "warn", CT_MANIFEST=manifest.name, **args)
    assert "1/1 repositories lost net passes" in summary.read_text().splitlines()[-1]
    manifest.write_text(json.dumps([task, {**task, "case": "omitted"}]))
    run(2, "error", CT_MANIFEST=manifest.name, **args)
    run(2, "error", CT_SUITE="suite.yaml", CT_MANIFEST=manifest.name)
    (root / "next.json").write_text("[]")
    run(2, "error", **args)
