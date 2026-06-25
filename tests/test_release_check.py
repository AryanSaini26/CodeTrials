from __future__ import annotations

from pathlib import Path

from codetrials.release import run_release_check


def test_release_check_runs_all(tmp_path: Path) -> None:
    report = run_release_check(tmp_path)
    names = {c.name for c in report.checks}
    assert {"redaction", "demo", "github-action", "compose", "self-test"} <= names


def test_redaction_and_demo_pass(tmp_path: Path) -> None:
    report = run_release_check(tmp_path)
    by_name = {c.name: c for c in report.checks}
    assert by_name["redaction"].ok
    assert by_name["demo"].ok
    assert by_name["github-action"].ok
    assert by_name["self-test"].ok


def test_repo_release_check_passes() -> None:
    # Run against the actual repository: compose, README CTA, and example suite
    # should all be present and valid.
    repo_root = Path(__file__).resolve().parents[1]
    report = run_release_check(repo_root)
    failures = {c.name: c.detail for c in report.failures}
    assert report.ok, f"release check failed: {failures}"
