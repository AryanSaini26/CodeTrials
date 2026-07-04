# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 4: package creation from playbooks."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.package import (
    PackageError,
    create_package_from_playbook,
    inspect_package,
    load_package,
    unpack_package,
    write_package,
)
from tests.skillchain_fixtures import playbook_package, playbook_yaml


def test_create_inspect_unpack(tmp_path: Path) -> None:
    package = playbook_package()
    assert package.manifest.package_type == "workgraph_playbook"
    assert "playbook.yaml" in package.content
    path = tmp_path / "p.ctskill"
    write_package(package, path)
    assert load_package(path).manifest.package_id == package.manifest.package_id
    meta = inspect_package(path)
    assert find_forbidden_keys(meta) == []
    out = unpack_package(path, tmp_path / "unpacked")
    assert (out / "content" / "playbook.yaml").is_file()


def test_malformed_playbook_rejected() -> None:
    with pytest.raises(PackageError):
        create_package_from_playbook("not: a valid playbook\n")


def test_sensitive_playbook_stricter() -> None:
    package = create_package_from_playbook(playbook_yaml("payment-release-gated"))
    assert "human_required" in package.manifest.required_guardrails
