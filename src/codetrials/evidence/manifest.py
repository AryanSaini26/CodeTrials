"""Build a tamper-evident evidence manifest for a suite run."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord
from codetrials.git.repo import run_git


@dataclass(frozen=True, slots=True)
class EvidenceArtifact:
    path: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class EvidenceRun:
    run_id: str
    agent_name: str
    task_id: str
    attempt: int
    status: str
    artifact_directory: str
    artifacts: tuple[EvidenceArtifact, ...]
    trace_sha256: str | None
    report_sha256: str | None


@dataclass(frozen=True, slots=True)
class EvidenceManifest:
    codetrials_version: str
    generated_at: str
    suite_run_id: str
    suite_name: str
    base_commit: str | None
    suite_file_sha256: str | None
    policy_file_sha256: str | None
    repo_remote_sha256: str | None
    agents: tuple[str, ...]
    runs: tuple[EvidenceRun, ...]


def build_manifest(
    history: RunRepository, repo_root: Path, suite_run_id: str
) -> EvidenceManifest:
    """Aggregate per-run artifact hashes into a suite-level manifest."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    runs = tuple(
        _evidence_run(record, repo_root)
        for record in history.list_agent_runs(suite_run_id)
    )
    agents = tuple(dict.fromkeys(run.agent_name for run in runs))
    return EvidenceManifest(
        codetrials_version=__version__,
        generated_at=datetime.now(UTC).isoformat(),
        suite_run_id=suite_run_id,
        suite_name=suite.suite_name,
        base_commit=suite.base_commit,
        suite_file_sha256=_file_sha256(Path(suite.suite_path)) if suite.suite_path else None,
        policy_file_sha256=_file_sha256(repo_root / "codetrials.policy.yaml"),
        repo_remote_sha256=_repo_remote_sha256(repo_root),
        agents=agents,
        runs=runs,
    )


def manifest_to_dict(manifest: EvidenceManifest) -> dict[str, object]:
    return asdict(manifest)


def _evidence_run(run: AgentRunRecord, repo_root: Path) -> EvidenceRun:
    # Read the run's stored artifact manifest for content hashes.
    run_dir = Path(run.artifact_directory)
    artifacts = _read_artifacts(run_dir, repo_root)
    by_kind = {artifact.path.rsplit("/", 1)[-1]: artifact for artifact in artifacts}
    return EvidenceRun(
        run_id=run.run_id,
        agent_name=run.agent_name,
        task_id=run.task_id,
        attempt=run.attempt,
        status=run.status,
        artifact_directory=_relative(run_dir, repo_root),
        artifacts=artifacts,
        trace_sha256=by_kind["trace.jsonl"].sha256 if "trace.jsonl" in by_kind else None,
        report_sha256=by_kind["report.json"].sha256 if "report.json" in by_kind else None,
    )


def _read_artifacts(run_dir: Path, repo_root: Path) -> tuple[EvidenceArtifact, ...]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.is_file():
        return ()
    try:
        payload = cast(object, json.loads(manifest_path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return ()
    if not isinstance(payload, dict):
        return ()
    records = cast("dict[str, object]", payload).get("artifacts", [])
    if not isinstance(records, list):
        return ()
    artifacts: list[EvidenceArtifact] = []
    for entry in cast("list[object]", records):
        if not isinstance(entry, dict):
            continue
        item = cast("dict[str, object]", entry)
        relative = item.get("relative_path")
        sha = item.get("sha256")
        size = item.get("size_bytes", 0)
        if not isinstance(relative, str) or not isinstance(sha, str):
            continue
        artifacts.append(
            EvidenceArtifact(
                path=_relative(run_dir / relative, repo_root),
                sha256=sha,
                size_bytes=int(size) if isinstance(size, int) else 0,
            )
        )
    return tuple(artifacts)


def _relative(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _repo_remote_sha256(repo_root: Path) -> str | None:
    result = run_git(repo_root, "config", "--get", "remote.origin.url")
    if result.returncode != 0:
        return None
    remote = result.stdout.strip()
    if not remote:
        return None
    return hashlib.sha256(remote.encode("utf-8")).hexdigest()
