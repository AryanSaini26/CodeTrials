import hashlib
import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.runtime import CommandResult
from codetrials.storage import ArtifactStore


def test_writes_hashed_artifacts_manifest_and_command_logs(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path, "run-001")

    record = store.write_text("prompt.txt", "hello", kind="prompt")
    store.record_command(
        "verify tests",
        1,
        CommandResult(
            argv=("python", "-V"),
            exit_code=0,
            duration_ms=12,
            stdout="Python\n",
            stderr="",
        ),
    )

    assert record.sha256 == hashlib.sha256(b"hello").hexdigest()
    assert (store.run_root / "commands/001_verify-tests.json").exists()
    manifest = cast(
        dict[str, list[dict[str, object]]],
        json.loads((store.run_root / "manifest.json").read_text(encoding="utf-8")),
    )
    assert len(manifest["artifacts"]) == 4


def test_rejects_artifact_path_escape(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path, "run-001")

    with pytest.raises(ValueError, match="unsafe artifact path"):
        store.write_text("../outside", "bad", kind="test")


def test_registers_an_existing_incremental_artifact(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path, "run-001")
    trace = store.run_root / "trace.jsonl"
    trace.write_text('{"sequence":1}\n', encoding="utf-8")

    record = store.register_existing("trace.jsonl", kind="trace")

    assert record.sha256 == hashlib.sha256(trace.read_bytes()).hexdigest()
    assert record.size_bytes == trace.stat().st_size
    assert record.relative_path == "trace.jsonl"


def test_register_existing_rejects_missing_or_linked_files(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path, "run-001")

    with pytest.raises(ValueError, match="not a regular file"):
        store.register_existing("missing.jsonl", kind="trace")

    target = store.run_root / "target.jsonl"
    target.write_text("{}\n", encoding="utf-8")
    link = store.run_root / "linked.jsonl"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="not a regular file"):
        store.register_existing("linked.jsonl", kind="trace")
