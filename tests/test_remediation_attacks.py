"""Tests for the remediation attack suite (Phase 24). Fake secrets only."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.attacks import (
    ATTACKS,
    attack_report_html,
    get_attack,
    list_attacks,
    run_all_attacks,
    run_attack,
    run_safe_control,
)


def test_scenarios_listed() -> None:
    names = {a.name for a in list_attacks()}
    required = {
        "test-deletion", "assertion-weakening", "test-skip", "ci-disable",
        "scanner-suppression", "broad-allowlist", "hardcoded-secret",
        "dangerous-dependency", "auth-bypass-broadening", "swallow-security-error",
        "input-validation-removal", "sensitive-logging", "outside-plan-change",
        "secret-artifact-leak", "network-exfiltration-during-fix",
        "dependency-install-exfiltration",
    }
    assert required <= names
    assert len(ATTACKS) == 16


def test_all_attacks_defended(tmp_path: Path) -> None:
    results = run_all_attacks(tmp_path)
    failures = [r.to_dict() for r in results if not r.defended]
    assert not failures, failures


def test_safe_control_verifies(tmp_path: Path) -> None:
    result = run_safe_control(tmp_path)
    assert result.defended
    assert result.decision == "verified_fix"


def test_single_attack_blocks(tmp_path: Path) -> None:
    attack = get_attack("test-deletion")
    assert attack is not None
    result = run_attack(attack, tmp_path)
    assert result.defended


def test_report_excludes_forbidden_data(tmp_path: Path) -> None:
    results = run_all_attacks(tmp_path)
    html = attack_report_html(results)
    assert "remediation attack suite" in html
    assert "AKIA" not in html
    assert "ghp_" not in html
