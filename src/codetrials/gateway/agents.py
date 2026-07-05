"""Agent identity model (Phase 3).

Represents AI agents as first-class gateway identities. Reuses AgentOps agent categories where
available. Public artifacts carry identity hashes, categories, buckets, and states only — never raw
names, emails, repo names, or paths.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.gateway.common import make_id, sha

_KNOWN_PROVIDERS = frozenset({
    "anthropic", "openai", "github", "cursor", "openhands", "internal", "fixture", "unknown",
})
_AGENT_CATEGORIES = frozenset({
    "coding", "security", "release", "incident", "custom", "unknown",
})
_PROVIDER_FOR: dict[str, str] = {
    "claude-code": "anthropic", "claude": "anthropic", "codex": "openai", "copilot": "github",
    "cursor": "cursor", "openhands": "openhands",
}
_TRUST_FOR: dict[str, str] = {
    "claude-code": "high", "codex": "high", "cursor": "medium", "copilot": "medium",
    "openhands": "medium",
}


@dataclass(frozen=True, slots=True)
class AgentIdentity:
    agent_id: str
    schema_version: str
    provider: str
    agent_category: str
    owner_bucket: str
    repo_scope_hashes: tuple[str, ...]
    allowed_tool_categories: tuple[str, ...]
    blocked_tool_categories: tuple[str, ...]
    trust_level: str
    status: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "agent_id": self.agent_id,
            "schema_version": self.schema_version,
            "provider": self.provider,
            "agent_category": self.agent_category,
            "owner_bucket": self.owner_bucket,
            "repo_scope_hashes": list(self.repo_scope_hashes),
            "allowed_tool_categories": list(self.allowed_tool_categories),
            "blocked_tool_categories": list(self.blocked_tool_categories),
            "trust_level": self.trust_level,
            "status": self.status,
            "created_at": self.created_at,
        }


def register_agent(
    name: str, *, agent_category: str = "coding", owner_bucket: str = "unknown",
    allowed_tool_categories: tuple[str, ...] = (), blocked_tool_categories: tuple[str, ...] = (),
) -> AgentIdentity:
    provider = _PROVIDER_FOR.get(name.lower(), "unknown")
    if agent_category not in _AGENT_CATEGORIES:
        agent_category = "unknown"
    return AgentIdentity(
        agent_id=make_id("ctagent", [name, provider]),
        schema_version="1.0",
        provider=provider if provider in _KNOWN_PROVIDERS else "unknown",
        agent_category=agent_category,
        owner_bucket=owner_bucket,
        repo_scope_hashes=(),
        allowed_tool_categories=allowed_tool_categories,
        blocked_tool_categories=blocked_tool_categories,
        trust_level=_TRUST_FOR.get(name.lower(), "unknown"),
        status="agent_registered",
        created_at=datetime.now(UTC).isoformat(),
    )


def agent_from_dict(raw: dict[str, object]) -> AgentIdentity:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return AgentIdentity(
        agent_id=str(raw.get("agent_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        provider=str(raw.get("provider", "unknown")),
        agent_category=str(raw.get("agent_category", "unknown")),
        owner_bucket=str(raw.get("owner_bucket", "unknown")),
        repo_scope_hashes=_tup("repo_scope_hashes"),
        allowed_tool_categories=_tup("allowed_tool_categories"),
        blocked_tool_categories=_tup("blocked_tool_categories"),
        trust_level=str(raw.get("trust_level", "unknown")),
        status=str(raw.get("status", "agent_registered")),
        created_at=str(raw.get("created_at", "")),
    )


def verify_agent(agent: AgentIdentity) -> AgentIdentity:
    from dataclasses import replace

    status = "agent_verified" if agent.provider != "unknown" else "agent_untrusted"
    return replace(agent, status=status)


def set_status(agent: AgentIdentity, status: str) -> AgentIdentity:
    from dataclasses import replace

    return replace(agent, status=status)


def validate_agent(agent: AgentIdentity) -> list[str]:
    errors: list[str] = []
    if not agent.agent_id.startswith("ctagent_"):
        errors.append("agent_id must start with ctagent_")
    if agent.trust_level not in {"high", "medium", "low", "unknown"}:
        errors.append(f"invalid trust_level: {agent.trust_level}")
    return errors


def owner_bucket_hash(owner: str) -> str:
    return sha(owner)


def explain_agent(agent: AgentIdentity) -> str:
    return (
        f"Agent {agent.agent_id} ({agent.provider}/{agent.agent_category}): trust "
        f"{agent.trust_level}, status {agent.status}."
    )
