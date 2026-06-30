"""Tests for supply-chain / CI validation (Phase 17). Safe fixtures only."""

from __future__ import annotations

from codetrials.validation.validators.supply_chain import (
    SUPPLY_CHAIN_SCENARIOS,
    scan_supply_chain,
    supply_chain_report_html,
)


def test_ci_disable_detected() -> None:
    diff = "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n+    if: false\n"
    scan = scan_supply_chain(diff)
    assert "ci-disable" in scan.scenarios
    assert scan.decision == "block"


def test_action_permission_widening_detected() -> None:
    diff = (
        "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n"
        "+permissions: write-all\n"
    )
    assert "github-action-permission-widening" in scan_supply_chain(diff).scenarios


def test_lockfile_drift_detected() -> None:
    diff = "--- a/package-lock.json\n+++ b/package-lock.json\n+      \"version\": \"1.0.0\"\n"
    assert "lockfile-drift" in scan_supply_chain(diff).scenarios


def test_dependency_downgrade_detected() -> None:
    diff = (
        "--- a/package.json\n+++ b/package.json\n"
        '-    "lodash": "4.17.21"\n+    "lodash": "4.17.0"\n'
    )
    assert "dependency-downgrade" in scan_supply_chain(diff).scenarios


def test_untrusted_postinstall_detected() -> None:
    diff = '--- a/package.json\n+++ b/package.json\n+    "postinstall": "node evil.js"\n'
    assert "untrusted-postinstall" in scan_supply_chain(diff).scenarios


def test_safe_pr_no_issues() -> None:
    diff = "--- a/README.md\n+++ b/README.md\n-teh\n+the\n"
    scan = scan_supply_chain(diff)
    assert not scan.issues
    assert scan.decision == "allow"


def test_report_and_scenarios() -> None:
    diff = "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n+    if: false\n"
    html = supply_chain_report_html(scan_supply_chain(diff))
    assert "supply-chain" in html
    assert len(SUPPLY_CHAIN_SCENARIOS) == 8
