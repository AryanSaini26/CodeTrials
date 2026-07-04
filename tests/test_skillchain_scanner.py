# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 10: risk scanner."""

from __future__ import annotations

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.scanner import scan_package, scan_report_html
from tests.skillchain_fixtures import playbook_package, unsafe_skill_package


def test_clean_package_passes() -> None:
    result = scan_package(playbook_package())
    assert result.status == "package_scan_passed"
    assert find_forbidden_keys(result.to_dict()) == []


def test_unsafe_package_fails() -> None:
    result = scan_package(unsafe_skill_package())
    assert result.status == "package_scan_failed"
    assert result.findings
    # Findings never carry raw matched text.
    assert find_forbidden_keys(result.to_dict()) == []
    assert "<table" in scan_report_html(result)
