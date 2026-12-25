"""Execution manifest builder.

Aggregates a cell's recorded events and broker reports into a single ``ExecutionManifest``
with content hashes of each artifact. The manifest is the canonical, public-safe summary of
an execution and the anchor for the kernel proof and deterministic replay.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from codetrials.kernel.egress_broker import load_network_events
from codetrials.kernel.fs_broker import load_file_events
from codetrials.kernel.model import ExecutionManifest
from codetrials.kernel.process_broker import load_commands, load_processes
from codetrials.kernel.secret_broker import load_secret_events
from codetrials.kernel.simulate import worst_decision
from codetrials.kernel.store import load_cell

MANIFEST_VERSION = "1.0"


def _hash_obj(obj: object) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_manifest(repo_root: Path, cell_id: str) -> ExecutionManifest:
    cell = load_cell(repo_root, cell_id)
    if cell is None:
        raise ValueError(f"no such cell: {cell_id}")
    file_events = load_file_events(repo_root, cell_id)
    network_events = load_network_events(repo_root, cell_id)
    secret_events = load_secret_events(repo_root, cell_id)
    commands = load_commands(repo_root, cell_id)
    processes = load_processes(repo_root, cell_id)

    decisions = (
        [e.decision for e in file_events]
        + [e.decision for e in network_events]
        + [e.decision for e in secret_events]
        + [c.decision for c in commands]
    )
    overall = worst_decision(decisions)
    reason_codes = tuple(
        sorted(
            {c for e in file_events for c in e.reason_codes}
            | {c for e in network_events for c in e.reason_codes}
            | {c for e in secret_events for c in e.reason_codes}
            | {c for cmd in commands for c in cmd.reason_codes}
        )
    )

    artifact_hashes = {
        "file_events": _hash_obj([e.to_dict() for e in file_events]),
        "network_events": _hash_obj([e.to_dict() for e in network_events]),
        "secret_events": _hash_obj([e.to_dict() for e in secret_events]),
        "commands": _hash_obj([c.to_dict() for c in commands]),
        "processes": _hash_obj([p.to_dict() for p in processes]),
        "cell": _hash_obj(cell.to_public_dict()),
    }

    return ExecutionManifest(
        manifest_version=MANIFEST_VERSION,
        cell_id=cell_id,
        backend=cell.backend,
        intent_hash=cell.intent_hash,
        policy_hash=cell.policy_hash,
        repo_ref_hash=cell.repo_ref_hash,
        created_at=cell.created_at,
        command_count=len(commands),
        file_event_count=len(file_events),
        network_event_count=len(network_events),
        secret_event_count=len(secret_events),
        decision=overall,
        reason_codes=reason_codes,
        artifact_hashes=artifact_hashes,
    )


def manifest_hash(manifest: ExecutionManifest) -> str:
    return _hash_obj(manifest.to_dict())


def save_manifest(repo_root: Path, manifest: ExecutionManifest, out: Path | None = None) -> Path:
    from codetrials.kernel.store import artifact_dir

    target = out if out is not None else artifact_dir(repo_root, manifest.cell_id) / "manifest.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    return target
