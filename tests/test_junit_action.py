"""Exercise the actual composite command with only local runner files."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ACTION = Path(__file__).resolve().parents[1] / "action/junit/review.py"
PASS = '<testcase classname="c" name="private-id"/>'
SKIP = PASS.replace("/>", "><skipped/></testcase>")
NEW = PASS.replace("private-id", "other")


def action(
    tmp_path: Path,
    before: str,
    after: str,
    enforce: str,
    candidate: str = "new.xml",
    outcomes: tuple[str, str] = ("", ""),
) -> tuple[int, str]:
    for path, body in [("old.xml", before), ("new.xml", after)]:
        (tmp_path / path).write_text(f"<testsuite>{body}</testsuite>")
    output, summary = tmp_path / "out", tmp_path / "summary"
    proc = subprocess.run(
        [sys.executable, "-IS", str(ACTION)],
        cwd=tmp_path,
        env={
            **os.environ,
            "GITHUB_WORKSPACE": str(tmp_path),
            "CT_BEFORE": "old.xml",
            "CT_AFTER": candidate,
            "CT_ENFORCE": enforce,
            "CT_BASE_OUTCOME": outcomes[0],
            "CT_HEAD_OUTCOME": outcomes[1],
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(summary),
        },
        capture_output=True,
        text=True,
        timeout=15,
    )
    results = output.read_text()
    record = summary.read_text() if summary.exists() else ""
    assert "private-id" not in proc.stdout + proc.stderr + results + record
    assert ("CodeTrials" in record) == (proc.returncode != 2)
    return proc.returncode, results


@pytest.mark.parametrize(
    ("head", "enforce", "status", "verdict", "lost", "added", "removed"),
    [
        (PASS, "true", 0, "retained", 0, 0, 0),
        (SKIP, "false", 0, "review", 1, 0, 0),
        (SKIP, "true", 1, "review", 1, 0, 0),
        (NEW, "true", 1, "review", 1, 1, 1),
        (PASS + NEW, "false", 0, "review", 0, 1, 0),
    ],
)
def test_comparison(
    tmp_path: Path,
    head: str,
    enforce: str,
    status: int,
    verdict: str,
    lost: int,
    added: int,
    removed: int,
) -> None:
    assert action(tmp_path, PASS, head, enforce) == (
        status,
        f"verdict={verdict}\nlost={lost}\nadded={added}\nremoved={removed}\n",
    )


@pytest.mark.parametrize(
    ("base", "head", "path", "mode"),
    [
        (SKIP, PASS, "new.xml", "false"),
        (PASS, PASS + PASS, "new.xml", "true"),
        (PASS, "<", "new.xml", "false"),
        (PASS, PASS, "old.xml", "false"),
        (PASS, PASS, "new.xml", "yes"),
        (PASS, PASS, "outside.xml", "false"),
    ],
)
def test_invalid(tmp_path: Path, base: str, head: str, path: str, mode: str) -> None:
    (tmp_path / "outside.xml").symlink_to(Path(__file__).resolve())
    assert action(tmp_path, base, head, mode, path) == (2, "verdict=invalid\n")


@pytest.mark.parametrize("stage", ["baseline", "candidate"])
def test_aggregate_without_case_evidence(tmp_path: Path, stage: str) -> None:
    incomplete = f'<testsuite tests="2">{PASS}</testsuite>'
    args = (incomplete, PASS) if stage == "baseline" else (PASS, incomplete)
    assert action(tmp_path, *args, "false") == (2, "verdict=invalid\n")


@pytest.mark.parametrize(
    ("base", "head", "enforce", "status", "verdict"),
    [
        ("success", "success", "true", 0, "retained"),
        ("failure", "success", "false", 0, "review"),
        ("success", "failure", "true", 1, "review"),
        ("", "failure", "false", 0, "review"),
        ("failure", "failure", "true", 1, "review"),
        ("skipped", "success", "true", 2, "invalid"),
        ("success", "cancelled", "false", 2, "invalid"),
        ("success", "private-id", "false", 2, "invalid"),
    ],
)
def test_runner_outcomes(
    tmp_path: Path, base: str, head: str, enforce: str, status: int, verdict: str
) -> None:
    code, output = action(tmp_path, PASS, PASS, enforce, outcomes=(base, head))
    assert code == status
    assert output.splitlines()[0] == f"verdict={verdict}"
    if verdict == "review":
        assert "lost=0" in output
        assert "Runner failure reported" in (tmp_path / "summary").read_text()
