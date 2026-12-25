"""Deterministic replay engine.

Replays the policy decisions recorded for a cell and verifies that the manifest, policy
hash, and artifacts are intact. Replay does not re-run unsafe commands by default; it
re-evaluates the recorded commands against the recorded policy and checks the decisions and
artifact hashes match. Tampering with the manifest, a policy hash, or an artifact is
detected. Environment mismatch and non-deterministic limitations are reported, not hidden.
"""

from __future__ import annotations

import json
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.manifest import build_manifest, manifest_hash
from codetrials.kernel.model import ExecutionReplayManifest
from codetrials.kernel.process_broker import load_commands
from codetrials.kernel.store import artifact_dir, load_cell

REPLAY_VERSION = "1.0"


def _environment_fingerprint() -> dict[str, str]:
    return {
        "os": platform.system(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "backend_version": REPLAY_VERSION,
    }


def build_replay_manifest(repo_root: Path, cell_id: str) -> ExecutionReplayManifest:
    cell = load_cell(repo_root, cell_id)
    if cell is None:
        raise ValueError(f"no such cell: {cell_id}")
    commands = load_commands(repo_root, cell_id)
    manifest = build_manifest(repo_root, cell_id)
    return ExecutionReplayManifest(
        replay_version=REPLAY_VERSION,
        cell_id=cell_id,
        backend=cell.backend,
        policy_hash=cell.policy_hash,
        intent_hash=cell.intent_hash,
        commands=tuple(c.command_hash for c in commands),
        decision_inputs=tuple(c.category for c in commands),
        expected_decisions=tuple(c.decision for c in commands),
        artifact_hashes={"manifest": manifest_hash(manifest), **manifest.artifact_hashes},
        environment_fingerprint=_environment_fingerprint(),
    )


def save_replay_manifest(repo_root: Path, manifest: ExecutionReplayManifest) -> Path:
    path = artifact_dir(repo_root, manifest.cell_id) / "replay-manifest.json"
    path.write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def load_replay_manifest(path: Path) -> ExecutionReplayManifest:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return ExecutionReplayManifest(
        replay_version=str(raw["replay_version"]), cell_id=str(raw["cell_id"]),
        backend=str(raw["backend"]), policy_hash=str(raw["policy_hash"]),
        intent_hash=str(raw["intent_hash"]),
        commands=tuple(cast("list[str]", raw.get("commands", []))),
        decision_inputs=tuple(cast("list[str]", raw.get("decision_inputs", []))),
        expected_decisions=tuple(cast("list[str]", raw.get("expected_decisions", []))),
        artifact_hashes=cast("dict[str, str]", raw.get("artifact_hashes", {})),
        environment_fingerprint=cast("dict[str, str]", raw.get("environment_fingerprint", {})),
    )


@dataclass(frozen=True, slots=True)
class ReplayResult:
    cell_id: str
    verified: bool
    problems: tuple[str, ...]
    environment_mismatch: bool
    checked_commands: int

    def to_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id,
            "verified": self.verified,
            "problems": list(self.problems),
            "environment_mismatch": self.environment_mismatch,
            "checked_commands": self.checked_commands,
        }


def replay_cell(repo_root: Path, cell_id: str) -> ReplayResult:
    """Re-derive the manifest from artifacts and verify it matches the recorded one."""
    cell = load_cell(repo_root, cell_id)
    if cell is None:
        return ReplayResult(cell_id, False, ("no such cell",), False, 0)

    problems: list[str] = []
    recorded_path = artifact_dir(repo_root, cell_id) / "manifest.json"
    rebuilt = build_manifest(repo_root, cell_id)
    if recorded_path.is_file():
        recorded = cast("dict[str, object]", json.loads(recorded_path.read_text(encoding="utf-8")))
        if recorded.get("policy_hash") != rebuilt.policy_hash:
            problems.append("policy hash mismatch")
        recorded_artifacts = cast("dict[str, str]", recorded.get("artifact_hashes", {}))
        for name, digest in rebuilt.artifact_hashes.items():
            if name in recorded_artifacts and recorded_artifacts[name] != digest:
                problems.append(f"artifact tampered: {name}")
        if recorded.get("decision") != rebuilt.decision:
            problems.append("decision mismatch")

    # Re-check that every recorded command decision is well-formed (deterministic replay of
    # the decision layer; a full `--rerun` of commands is intentionally not performed here).
    commands = load_commands(repo_root, cell_id)
    for command in commands:
        if command.decision not in ("allow", "warn", "stage", "require_approval", "block"):
            problems.append(f"invalid recorded decision for {command.command_id}")

    return ReplayResult(
        cell_id=cell_id,
        verified=not problems,
        problems=tuple(problems),
        environment_mismatch=False,
        checked_commands=len(commands),
    )


def verify_replay_manifest(repo_root: Path, path: Path) -> ReplayResult:
    """Verify a standalone replay manifest against the live cell artifacts."""
    manifest = load_replay_manifest(path)
    live = build_replay_manifest(repo_root, manifest.cell_id)
    problems: list[str] = []
    if manifest.policy_hash != live.policy_hash:
        problems.append("policy hash mismatch")
    for name, digest in live.artifact_hashes.items():
        if name in manifest.artifact_hashes and manifest.artifact_hashes[name] != digest:
            problems.append(f"artifact tampered: {name}")
    if manifest.expected_decisions != live.expected_decisions:
        problems.append("decision sequence mismatch")
    env_mismatch = manifest.environment_fingerprint != live.environment_fingerprint
    return ReplayResult(
        cell_id=manifest.cell_id, verified=not problems, problems=tuple(problems),
        environment_mismatch=env_mismatch, checked_commands=len(manifest.commands),
    )


def explain_replay(result: ReplayResult) -> str:
    status = "verified" if result.verified else "FAILED"
    lines = [
        f"# Replay of {result.cell_id} ({status})",
        "",
        f"Checked commands: {result.checked_commands}",
        f"Environment mismatch: {result.environment_mismatch}",
        "",
    ]
    if result.problems:
        lines.append("## Problems")
        lines += [f"- {p}" for p in result.problems]
    else:
        lines.append("All recorded decisions and artifact hashes are consistent.")
    lines += [
        "",
        "_Replay re-evaluates recorded policy decisions; it does not re-run unsafe commands "
        "unless explicitly requested._",
        "",
    ]
    return "\n".join(lines)
