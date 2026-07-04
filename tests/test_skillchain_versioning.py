# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 19: versioning and updates."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.registry import init_registry, publish_package
from codetrials.skillchain.versioning import check_update, plan_update, update_kind
from tests.skillchain_fixtures import playbook_package


def test_update_kinds() -> None:
    assert update_kind("1.0.0", "1.0.1") == "patch"
    assert update_kind("1.0.0", "1.1.0") == "minor"
    assert update_kind("1.0.0", "2.0.0") == "major"
    assert update_kind("1.0.0", "1.0.0") == "none"


def test_check_and_plan(tmp_path: Path) -> None:
    reg = init_registry(tmp_path / "reg")
    publish_package(playbook_package("x", "1.0.0"), reg, confirm=True)
    publish_package(playbook_package("x", "2.0.0"), reg, confirm=True)
    check = check_update(reg, "x", "1.0.0")
    assert check.update_status == "package_update_available"
    plan = plan_update(reg, "x", "1.0.0")
    assert plan.decision == "package_install_requires_approval"  # major update
