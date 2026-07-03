"""Rollout scope model.

Defines a privacy-safe org/team/repo scope from collected evidence using buckets and hashes. Team
and repo identifiers are already bucketed in evidence; the scope records the distinct buckets and a
salted ``org_ref_hash`` derived from the local repo root. Never stores names, emails, or repo names.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.rollout.evidence import CollectedEvidence

_TIME_WINDOWS: frozenset[str] = frozenset({"30d", "90d", "180d", "custom"})


@dataclass(frozen=True, slots=True)
class RolloutScope:
    scope_id: str
    schema_version: str
    org_ref_hash: str
    team_buckets: tuple[str, ...]
    repo_buckets: tuple[str, ...]
    agent_categories: tuple[str, ...]
    time_window: str
    privacy_mode: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "scope_id": self.scope_id,
            "schema_version": self.schema_version,
            "org_ref_hash": self.org_ref_hash,
            "team_buckets": list(self.team_buckets),
            "repo_buckets": list(self.repo_buckets),
            "agent_categories": list(self.agent_categories),
            "time_window": self.time_window,
            "privacy_mode": self.privacy_mode,
            "created_at": self.created_at,
        }


def infer_scope(evidence: CollectedEvidence, *, org_ref_hash: str) -> RolloutScope:
    teams = sorted({r.team_bucket for r in evidence.rows}) or ["unknown"]
    repos = sorted({r.repo_bucket for r in evidence.rows}) or ["unknown"]
    agents = sorted({r.agent_category for r in evidence.rows}) or ["unknown"]
    window = evidence.time_window if evidence.time_window in _TIME_WINDOWS else "custom"
    seed = hashlib.sha256(
        f"{org_ref_hash}:{','.join(teams)}:{','.join(repos)}".encode()).hexdigest()[:12]
    return RolloutScope(
        scope_id=f"ctscope_{seed}",
        schema_version="1.0",
        org_ref_hash=org_ref_hash,
        team_buckets=tuple(teams),
        repo_buckets=tuple(repos),
        agent_categories=tuple(agents),
        time_window=window,
        privacy_mode="aggregate_only",
        created_at=datetime.now(UTC).isoformat(),
    )


def scope_from_dict(raw: dict[str, object]) -> RolloutScope:
    return RolloutScope(
        scope_id=str(raw.get("scope_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        org_ref_hash=str(raw.get("org_ref_hash", "")),
        team_buckets=tuple(str(t) for t in cast("list[object]", raw.get("team_buckets", []))),
        repo_buckets=tuple(str(t) for t in cast("list[object]", raw.get("repo_buckets", []))),
        agent_categories=tuple(str(t) for t in cast("list[object]",
                                                    raw.get("agent_categories", []))),
        time_window=str(raw.get("time_window", "custom")),
        privacy_mode=str(raw.get("privacy_mode", "aggregate_only")),
        created_at=str(raw.get("created_at", "")),
    )


def validate_scope(scope: RolloutScope) -> list[str]:
    errors: list[str] = []
    if not scope.scope_id.startswith("ctscope_"):
        errors.append("scope_id must start with ctscope_")
    if scope.privacy_mode != "aggregate_only":
        errors.append("privacy_mode must be aggregate_only")
    if scope.time_window not in _TIME_WINDOWS:
        errors.append(f"time_window must be one of {sorted(_TIME_WINDOWS)}")
    if not scope.org_ref_hash:
        errors.append("org_ref_hash required")
    return errors


def scope_ref_hash(repo_root: Path) -> str:
    return hashlib.sha256(("org:" + str(repo_root.resolve())).encode("utf-8")).hexdigest()
