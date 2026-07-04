# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 16-17: install planner and install/uninstall."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.install import install_package, plan_install, uninstall_package
from codetrials.skillchain.registry import init_registry, load_registry_package, publish_package
from tests.skillchain_fixtures import playbook_package, unsafe_skill_package


def _compatible_repo(tmp_path: Path) -> Path:
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    return tmp_path


def test_signed_package_install(tmp_path: Path) -> None:
    repo = _compatible_repo(tmp_path / "repo")
    reg = init_registry(tmp_path / "reg")
    publish_package(playbook_package("billing-limits"), reg, confirm=True)
    package = load_registry_package(reg, "billing-limits")
    plan = plan_install(package, repo, registry_root=reg)
    assert plan.decision in {"package_install_allowed", "package_install_requires_approval"}
    assert find_forbidden_keys(plan.to_dict()) == []
    dry = install_package(package, repo, plan, confirm=False)
    assert dry["dry_run"] is True
    result = install_package(package, repo, plan, confirm=True)
    assert result["dry_run"] is False
    assert (repo / ".codetrials" / "skills" / "billing-limits" / "playbook.yaml").is_file()
    un = uninstall_package(repo, "billing-limits", confirm=True)
    assert un["removed"] is True


def test_risky_package_blocked(tmp_path: Path) -> None:
    repo = _compatible_repo(tmp_path / "repo")
    plan = plan_install(unsafe_skill_package(), repo)
    assert plan.decision == "package_install_blocked"
