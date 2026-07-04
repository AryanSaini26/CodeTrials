# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 15: local registry."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.skillchain.registry import (
    RegistryError,
    init_registry,
    list_registry,
    load_registry_package,
    publish_package,
    search_registry,
    show_registry_package,
)
from tests.skillchain_fixtures import playbook_package


def test_publish_requires_confirm(tmp_path: Path) -> None:
    with pytest.raises(RegistryError):
        publish_package(playbook_package(), tmp_path / "reg", confirm=False)


def test_publish_list_search_show(tmp_path: Path) -> None:
    reg = init_registry(tmp_path / "reg")
    publish_package(playbook_package("billing-limits"), reg, confirm=True)
    assert list_registry(reg)
    assert search_registry(reg, "billing")
    assert show_registry_package(reg, "billing-limits")["latest"]
    # Registry-stored package embeds signature + provenance.
    loaded = load_registry_package(reg, "billing-limits")
    assert loaded.signature is not None
    assert loaded.provenance is not None


def test_duplicate_blocked(tmp_path: Path) -> None:
    reg = init_registry(tmp_path / "reg")
    publish_package(playbook_package("x"), reg, confirm=True)
    with pytest.raises(RegistryError):
        publish_package(playbook_package("x"), reg, confirm=True)
