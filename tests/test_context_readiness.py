from __future__ import annotations

from pathlib import Path

from codetrials.release.v1_2 import (
    context_firewall_checks,
    v1_2_readiness,
    v1_2_readiness_summary,
    write_readiness_reports,
)

_ROOT = Path(__file__).resolve().parents[1]


def test_context_firewall_checks_present() -> None:
    checks = context_firewall_checks(_ROOT)
    names = {c.name for c in checks}
    assert "CF: action gate" in names
    assert "CF: attack suite" in names
    assert "CF: demo lab" in names


def test_context_firewall_checks_pass() -> None:
    checks = context_firewall_checks(_ROOT)
    failing = [c for c in checks if c.status == "fail"]
    assert not failing, f"failing CF checks: {[c.name for c in failing]}"


def test_attack_and_demo_suites_pass_in_readiness() -> None:
    checks = {c.name: c for c in context_firewall_checks(_ROOT)}
    assert checks["CF: attack suite"].status == "ok"
    assert checks["CF: demo lab"].status == "ok"


def test_full_v1_2_readiness_runs() -> None:
    checks = v1_2_readiness(_ROOT)
    summary = v1_2_readiness_summary(checks)
    assert summary["ok"] >= 40
    # The whole milestone (Standard + Context Firewall) should be green.
    assert summary["fail"] == 0


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = context_firewall_checks(_ROOT)
    directory = write_readiness_reports(tmp_path, checks)
    assert (directory / "v1.2-context-firewall-readiness.json").is_file()
    assert (directory / "v1.2-context-firewall-readiness.md").is_file()
    assert (directory / "v1.2-context-firewall-readiness.html").is_file()
