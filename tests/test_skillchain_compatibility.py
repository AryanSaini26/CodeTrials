# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 12: compatibility checker."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.compatibility import check_compatibility, detect_repo_signals
from tests.skillchain_fixtures import playbook_package


def test_compatible_repo(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / "uv.lock").write_text("v=1\n", encoding="utf-8")
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    result = check_compatibility(playbook_package(), tmp_path)
    assert result.compatibility_bucket in {"compatible", "partially_compatible"}
    assert find_forbidden_keys(result.to_dict()) == []


def test_empty_repo_incompatible_for_sensitive(tmp_path: Path) -> None:
    from codetrials.skillchain.package import create_package_from_playbook
    from tests.skillchain_fixtures import playbook_yaml

    package = create_package_from_playbook(playbook_yaml("payment-release-gated"))
    result = check_compatibility(package, tmp_path)
    assert result.compatibility_bucket == "incompatible"
    assert detect_repo_signals(tmp_path).languages == ("unknown",)
