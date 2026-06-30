"""Tests for validation attack packs (Phase 24)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.validation.packs import (
    VALIDATION_PACKS,
    get_pack,
    install_pack,
    list_packs,
    verify_packs,
)
from codetrials.validation.store import validation_dir


def test_packs_listed() -> None:
    ids = {p.pack_id for p in list_packs()}
    expected = {
        "broken-access-control-basic", "idor-object-ownership", "sqli-safe-regression",
        "xss-output-encoding", "path-traversal-safe-fixture", "ssrf-local-mock",
        "dependency-reachability-basic", "supply-chain-ci-integrity", "ai-patch-regression",
    }
    assert expected <= ids


def test_install_and_verify(tmp_path: Path) -> None:
    pack = install_pack(tmp_path, "idor-object-ownership")
    assert pack is not None
    assert (validation_dir(tmp_path) / "packs" / "idor-object-ownership.json").is_file()
    assert verify_packs(tmp_path) == []


def test_tampered_pack_detected(tmp_path: Path) -> None:
    install_pack(tmp_path, "sqli-safe-regression")
    path = validation_dir(tmp_path) / "packs" / "sqli-safe-regression.json"
    data = json.loads(path.read_text())
    data["content_hash"] = "0" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    assert verify_packs(tmp_path)


def test_unknown_pack(tmp_path: Path) -> None:
    assert install_pack(tmp_path, "nope") is None
    assert get_pack("nope") is None


def test_pack_hash_stable() -> None:
    for pack in VALIDATION_PACKS:
        assert pack.content_hash() == pack.content_hash()
