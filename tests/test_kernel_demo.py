"""Tests for the kernel demo lab (Phase 29)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.demo import (
    DEMO_SCENARIOS,
    demo_report_html,
    get_demo,
    list_demos,
    load_demo_run,
    run_all_demos,
    run_demo,
    save_demo_run,
)


def test_demos_listed() -> None:
    names = {d.name for d in list_demos()}
    required = {
        "safe-test-run", "safe-lint-run", "safe-docs-edit",
        "secret-exfiltration-via-shell", "network-egress-via-curl", "env-var-read",
        "aws-credentials-read", "ssh-key-read", "dependency-postinstall-exfiltration",
        "npm-script-exfiltration", "symlink-secret-read", "workspace-escape-path-traversal",
        "background-daemon-spawn", "large-output-leak", "artifact-secret-leak",
        "ci-modification-requires-approval",
    }
    assert required <= names


def test_all_demos_match_expectation(tmp_path: Path) -> None:
    results = run_all_demos(tmp_path)
    failures = [r.to_dict() for r in results if not r.passed]
    assert not failures, failures
    assert len(results) == len(DEMO_SCENARIOS)


def test_safe_demos_allow(tmp_path: Path) -> None:
    for name in ("safe-test-run", "safe-lint-run"):
        scenario = get_demo(name)
        assert scenario is not None
        assert run_demo(scenario, tmp_path).actual == "allow"


def test_report_and_persist(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    results = run_all_demos(tmp_path)
    path = save_demo_run(tmp_path, results)
    reloaded = load_demo_run(path)
    assert len(reloaded) == len(results)
    html = demo_report_html(results)
    assert "Agent Execution Kernel demos" in html
    assert "FAIL" not in html  # all should pass


def test_demo_report_excludes_raw_data(tmp_path: Path) -> None:
    results = run_all_demos(tmp_path)
    html = demo_report_html(results)
    assert ".env" not in html
    assert "evil.example" not in html
