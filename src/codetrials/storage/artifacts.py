"""Atomic, content-addressed metadata for run artifacts."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

from codetrials.risk.secrets import scan_and_redact
from codetrials.runtime import CommandResult


@dataclass(frozen=True, slots=True)
class ArtifactRecord:
    kind: str
    relative_path: str
    sha256: str
    size_bytes: int


class ArtifactStore:
    """Persist a single run's evidence beneath a repository-owned directory."""

    def __init__(
        self,
        repository_root: Path,
        run_id: str,
        *,
        suite_run_id: str | None = None,
        agent_name: str | None = None,
        task_id: str | None = None,
        attempt: int = 1,
    ) -> None:
        self.run_id = run_id
        runs_root = repository_root.resolve() / ".codetrials" / "runs"
        if suite_run_id is None:
            self.run_root = runs_root / run_id
        else:
            if agent_name is None or task_id is None:
                raise ValueError("grouped artifacts require agent_name and task_id")
            self.run_root = (
                runs_root
                / _safe_name(suite_run_id)
                / "agents"
                / _safe_name(agent_name)
                / _safe_name(task_id)
                / f"attempt-{attempt}"
            )
        self.run_root.mkdir(parents=True, exist_ok=True)
        self._records: list[ArtifactRecord] = []

    @property
    def records(self) -> tuple[ArtifactRecord, ...]:
        return tuple(self._records)

    def write_text(self, relative_path: str, content: str, *, kind: str) -> ArtifactRecord:
        return self.write_bytes(relative_path, content.encode(), kind=kind)

    def write_json(self, relative_path: str, content: object, *, kind: str) -> ArtifactRecord:
        serialized = json.dumps(content, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

        # Redact decoded strings so quotes and newlines remain valid JSON.
        def clean(match: re.Match[str]) -> str:
            text: str = json.loads(match.group())
            return json.dumps(scan_and_redact(text, relative_path).text, ensure_ascii=False)

        serialized = re.sub(r'"(?:[^"\\]|\\.)*"', clean, serialized)
        return self.write_text(relative_path, serialized, kind=kind)

    def write_bytes(self, relative_path: str, content: bytes, *, kind: str) -> ArtifactRecord:
        destination = self._destination(relative_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(destination, content)
        record = ArtifactRecord(
            kind=kind,
            relative_path=relative_path,
            sha256=hashlib.sha256(content).hexdigest(),
            size_bytes=len(content),
        )
        self._records.append(record)
        self._write_manifest()
        return record

    def register_existing(self, relative_path: str, *, kind: str) -> ArtifactRecord:
        """Register a completed artifact that was written incrementally.

        Incremental writers such as the trace recorder cannot use the store's atomic
        write helpers. Registration is deliberately explicit so the completed file is
        hashed once, after its writer has been closed.
        """
        destination = self._destination(relative_path)
        if not destination.is_file() or destination.is_symlink():
            raise ValueError(f"artifact is not a regular file: {relative_path!r}")
        digest = hashlib.sha256()
        size_bytes = 0
        with destination.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                digest.update(chunk)
                size_bytes += len(chunk)
        record = ArtifactRecord(
            kind=kind,
            relative_path=relative_path,
            sha256=digest.hexdigest(),
            size_bytes=size_bytes,
        )
        self._records.append(record)
        self._write_manifest()
        return record

    def record_command(
        self, phase: str, sequence: int, result: CommandResult
    ) -> tuple[ArtifactRecord, ...]:
        stem = f"commands/{sequence:03d}_{_safe_name(phase)}"
        stdout = self.write_text(f"{stem}.stdout.log", result.stdout, kind="command_stdout")
        stderr = self.write_text(f"{stem}.stderr.log", result.stderr, kind="command_stderr")
        metadata = self.write_json(
            f"{stem}.json",
            {
                "argv": list(result.argv),
                "duration_ms": result.duration_ms,
                "exit_code": result.exit_code,
                "stderr_path": stderr.relative_path,
                "stdout_path": stdout.relative_path,
                "timed_out": result.timed_out,
            },
            kind="command_metadata",
        )
        return stdout, stderr, metadata

    def _destination(self, relative_path: str) -> Path:
        pure_path = PurePosixPath(relative_path)
        if pure_path.is_absolute() or ".." in pure_path.parts or not pure_path.parts:
            raise ValueError(f"unsafe artifact path: {relative_path!r}")
        return self.run_root.joinpath(*pure_path.parts)

    def _write_manifest(self) -> None:
        content = (
            json.dumps(
                {"artifacts": [asdict(record) for record in self._records]},
                indent=2,
                sort_keys=True,
            ).encode()
            + b"\n"
        )
        _atomic_write(self.run_root / "manifest.json", content)


def _atomic_write(path: Path, content: bytes) -> None:
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _safe_name(value: str) -> str:
    normalized = "".join(character if character.isalnum() else "-" for character in value)
    return normalized.strip("-") or "command"
