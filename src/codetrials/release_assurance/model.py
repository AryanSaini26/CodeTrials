"""Release candidate model.

A release candidate is the public-safe header for a change under release evaluation: where it
came from, whether it is AI-generated, which agent produced it, and a link (by hash) to the
collected evidence context. No raw repo names, paths, titles, or bodies are stored.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime

SCHEMA_VERSION = "1.0"
SOURCES: tuple[str, ...] = ("github_pr", "gitlab_mr", "local_fixture", "manual")
CHANGE_TYPES: tuple[str, ...] = ("ai_generated", "human", "hybrid", "unknown")
AGENT_CATEGORIES: tuple[str, ...] = ("claude", "codex", "copilot", "cursor", "unknown")


class CandidateError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ReleaseCandidate:
    release_candidate_id: str
    schema_version: str
    source: str
    change_type: str
    agent_category: str
    repo_ref_hash: str
    base_sha: str
    head_sha: str
    evidence_context_hash: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "release_candidate_id": self.release_candidate_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "change_type": self.change_type,
            "agent_category": self.agent_category,
            "repo_ref_hash": self.repo_ref_hash,
            "base_sha": self.base_sha,
            "head_sha": self.head_sha,
            "evidence_context_hash": self.evidence_context_hash,
            "created_at": self.created_at,
        }


def _norm(value: str, allowed: tuple[str, ...]) -> str:
    return value if value in allowed else "unknown"


def build_candidate(
    header: dict[str, object], evidence_context_hash: str, repo_ref_hash: str
) -> ReleaseCandidate:
    source = str(header.get("source", "local_fixture"))
    source = source if source in SOURCES else "local_fixture"
    base_sha = str(header.get("base_sha", ""))
    head_sha = str(header.get("head_sha", ""))
    seed = f"{repo_ref_hash}:{base_sha}:{head_sha}:{evidence_context_hash}"
    return ReleaseCandidate(
        release_candidate_id=f"ctrel_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        schema_version=SCHEMA_VERSION,
        source=source,
        change_type=_norm(str(header.get("change_type", "unknown")), CHANGE_TYPES),
        agent_category=_norm(str(header.get("agent_category", "unknown")), AGENT_CATEGORIES),
        repo_ref_hash=repo_ref_hash,
        base_sha=base_sha,
        head_sha=head_sha,
        evidence_context_hash=evidence_context_hash,
        created_at=datetime.now(UTC).isoformat(),
    )


def candidate_from_dict(item: dict[str, object]) -> ReleaseCandidate:
    return ReleaseCandidate(
        release_candidate_id=str(item.get("release_candidate_id", "")),
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
        source=str(item.get("source", "local_fixture")),
        change_type=str(item.get("change_type", "unknown")),
        agent_category=str(item.get("agent_category", "unknown")),
        repo_ref_hash=str(item.get("repo_ref_hash", "")),
        base_sha=str(item.get("base_sha", "")),
        head_sha=str(item.get("head_sha", "")),
        evidence_context_hash=str(item.get("evidence_context_hash", "")),
        created_at=str(item.get("created_at", "")),
    )


def validate_candidate(candidate: ReleaseCandidate) -> list[str]:
    problems: list[str] = []
    if candidate.source not in SOURCES:
        problems.append(f"invalid source: {candidate.source}")
    if candidate.change_type not in CHANGE_TYPES:
        problems.append(f"invalid change_type: {candidate.change_type}")
    if candidate.agent_category not in AGENT_CATEGORIES:
        problems.append(f"invalid agent_category: {candidate.agent_category}")
    if not candidate.evidence_context_hash:
        problems.append("missing evidence_context_hash")
    if not candidate.release_candidate_id.startswith("ctrel_"):
        problems.append("invalid release_candidate_id")
    return problems
