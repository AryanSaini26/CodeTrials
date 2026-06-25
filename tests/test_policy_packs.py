from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.policy import (
    POLICY_PACKS,
    active_pack,
    get_pack,
    install_pack,
    list_pack_names,
    run_pack_fixtures,
    set_active_pack,
    write_pack_files,
)


def test_expected_packs_present() -> None:
    assert set(list_pack_names()) == {
        "startup-standard",
        "fintech-strict",
        "healthcare-phi-safe",
        "enterprise-conservative",
        "open-source-maintainer",
        "ai-agent-rollout",
        "slack-agent-governance",
        "github-agent-governance",
    }


@pytest.mark.parametrize("name", sorted(list_pack_names()))
def test_every_pack_fixture_passes(name: str) -> None:
    results = run_pack_fixtures(get_pack(name))
    assert results
    assert all(r.ok for r in results), [r for r in results if not r.ok]


@pytest.mark.parametrize("name", sorted(list_pack_names()))
def test_every_pack_is_versioned(name: str) -> None:
    pack = get_pack(name)
    assert pack.version
    assert pack.description


def test_install_writes_policy(tmp_path: Path) -> None:
    dest = tmp_path / "codetrials.policy.yaml"
    install_pack(get_pack("fintech-strict"), dest)
    assert "mode: block" in dest.read_text(encoding="utf-8")


def test_active_pack_roundtrip(tmp_path: Path) -> None:
    assert active_pack(tmp_path) is None
    set_active_pack(tmp_path, "ai-agent-rollout")
    assert active_pack(tmp_path) == "ai-agent-rollout"


def test_unknown_pack_raises() -> None:
    with pytest.raises(ValueError):
        get_pack("nope")


def test_write_pack_files_materializes(tmp_path: Path) -> None:
    root = write_pack_files(tmp_path)
    for name in POLICY_PACKS:
        assert (root / name / "policy.yaml").exists()
        assert (root / name / "README.md").exists()
        assert (root / name / "meta.yaml").exists()
        assert (root / name / "fixtures").is_dir()
