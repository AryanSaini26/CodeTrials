from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.intelligence import (
    apply_pack,
    build_feed,
    build_packs,
    diff_feed,
    get_pack,
    installed_packs,
    is_applied,
    load_feed,
    requires_satisfied,
    rollback_pack,
    seed_advisories,
    verify_feed,
    verify_pack,
    write_feed,
)
from codetrials.intelligence.packs import PackError


def test_feed_lists_signed_packs_and_advisories() -> None:
    feed = build_feed()
    assert feed.advisories
    assert feed.packs
    assert verify_feed(feed) == []


def test_packs_built_from_advisories() -> None:
    packs = build_packs(seed_advisories())
    ids = {p.pack_id for p in packs}
    assert "agent-ci-weakening-2026-07" in ids
    for pack in packs:
        assert verify_pack(pack) is True
        assert "policy.yaml" in pack.contents


def test_pack_tamper_detected() -> None:
    pack = build_packs(seed_advisories())[0]
    spoofed = replace(pack, contents={**pack.contents, "policy.yaml": "rules: []\n"})
    assert verify_pack(spoofed) is False


def test_feed_roundtrip(tmp_path: Path) -> None:
    feed = build_feed()
    path = write_feed(tmp_path / "feed.json", feed)
    loaded = load_feed(path)
    assert verify_feed(loaded) == []
    assert len(loaded.packs) == len(feed.packs)
    # Directory-based load also works.
    assert verify_feed(load_feed(tmp_path)) == []


def test_diff_reports_new(tmp_path: Path) -> None:
    feed = build_feed()
    result = diff_feed(feed, known_advisories=set(), known_packs=set())
    assert result.verified is True
    assert "CTA-2026-001" in result.new_advisories
    assert "agent-ci-weakening-2026-07" in result.new_packs


def test_apply_dry_run_writes_nothing(tmp_path: Path) -> None:
    feed = build_feed()
    pack = get_pack(feed, "agent-ci-weakening-2026-07")
    assert pack is not None
    result = apply_pack(tmp_path, pack, dry_run=True)
    assert result.dry_run is True
    assert {c.action for c in result.changes} == {"create"}
    assert is_applied(tmp_path, pack.pack_id) is False


def test_apply_and_rollback(tmp_path: Path) -> None:
    feed = build_feed()
    pack = get_pack(feed, "agent-ci-weakening-2026-07")
    assert pack is not None
    apply_pack(tmp_path, pack, dry_run=False)
    assert is_applied(tmp_path, pack.pack_id) is True
    assert pack.pack_id in installed_packs(tmp_path)
    restored = rollback_pack(tmp_path, pack.pack_id)
    assert restored
    assert is_applied(tmp_path, pack.pack_id) is False


def test_apply_backs_up_modified_file(tmp_path: Path) -> None:
    feed = build_feed()
    pack = get_pack(feed, "agent-ci-weakening-2026-07")
    assert pack is not None
    apply_pack(tmp_path, pack, dry_run=False)
    # Simulate a local edit, then reapply: the prior content must be backed up.
    target = tmp_path / ".codetrials" / "intelligence" / "installed" / pack.pack_id / "policy.yaml"
    target.write_text("rules:\n  - id: local-custom\n", encoding="utf-8")
    result = apply_pack(tmp_path, pack, dry_run=False)
    assert result.backup_dir is not None
    backups = list(Path(result.backup_dir).glob("policy.yaml"))
    assert backups and "local-custom" in backups[0].read_text(encoding="utf-8")


def test_apply_rejects_unsigned_pack(tmp_path: Path) -> None:
    pack = build_packs(seed_advisories())[0]
    unsigned = replace(pack, signature="")
    with pytest.raises(PackError):
        apply_pack(tmp_path, unsigned, dry_run=False)


def test_requires_satisfied() -> None:
    pack = build_packs(seed_advisories())[0]
    assert requires_satisfied(pack) is True
    assert requires_satisfied(replace(pack, requires_codetrials=">=99.0.0")) is False
