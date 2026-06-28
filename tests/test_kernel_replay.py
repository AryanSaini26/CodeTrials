"""Tests for the deterministic replay engine and manifest (Phase 18)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.kernel.manifest import build_manifest, manifest_hash, save_manifest
from codetrials.kernel.replay import (
    build_replay_manifest,
    explain_replay,
    replay_cell,
    save_replay_manifest,
    verify_replay_manifest,
)
from codetrials.kernel.runner import create_execution_cell, run_in_cell


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def _run(tmp_path: Path) -> tuple[Path, str]:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "cat .env")
    run_in_cell(repo, "latest", "python -m pytest")
    return repo, cell.cell_id


def test_manifest_built(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    manifest = build_manifest(repo, cell_id)
    assert manifest.cell_id == cell_id
    assert manifest.decision == "block"  # cat .env blocks
    assert "file_events" in manifest.artifact_hashes


def test_replay_verifies(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    save_manifest(repo, build_manifest(repo, cell_id))
    result = replay_cell(repo, cell_id)
    assert result.verified
    assert result.checked_commands >= 2


def test_replay_detects_tampered_manifest(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    manifest = build_manifest(repo, cell_id)
    path = save_manifest(repo, manifest)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["decision"] = "allow"  # tamper
    path.write_text(json.dumps(data), encoding="utf-8")
    result = replay_cell(repo, cell_id)
    assert not result.verified
    assert any("decision" in p for p in result.problems)


def test_replay_detects_policy_hash_mismatch(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    manifest = build_manifest(repo, cell_id)
    path = save_manifest(repo, manifest)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["policy_hash"] = "deadbeef"
    path.write_text(json.dumps(data), encoding="utf-8")
    result = replay_cell(repo, cell_id)
    assert not result.verified
    assert any("policy hash" in p for p in result.problems)


def test_replay_manifest_roundtrip_and_verify(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    replay_manifest = build_replay_manifest(repo, cell_id)
    path = save_replay_manifest(repo, replay_manifest)
    result = verify_replay_manifest(repo, path)
    assert result.verified


def test_replay_manifest_detects_artifact_tamper(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    replay_manifest = build_replay_manifest(repo, cell_id)
    path = save_replay_manifest(repo, replay_manifest)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["artifact_hashes"]["file_events"] = "0" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    result = verify_replay_manifest(repo, path)
    assert not result.verified
    assert any("tampered" in p for p in result.problems)


def test_explain_replay(tmp_path: Path) -> None:
    repo, cell_id = _run(tmp_path)
    save_manifest(repo, build_manifest(repo, cell_id))
    text = explain_replay(replay_cell(repo, cell_id))
    assert "Replay of" in text
    assert manifest_hash(build_manifest(repo, cell_id))
