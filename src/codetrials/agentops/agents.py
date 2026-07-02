"""AgentOps agent registry.

A thin, public-safe capability model over the existing CodeTrials agent presets
(:mod:`codetrials.agents.presets`). Known agents map to a provider, execution mode, capability
set, and cost model. Fixture agents (``fixture-good`` / ``fixture-risky``) are deterministic and
require no external tools, so tests and demos run fully offline.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import asdict, dataclass
from typing import cast

PROVIDERS: tuple[str, ...] = (
    "anthropic",
    "openai",
    "github",
    "cursor",
    "openhands",
    "internal",
    "fixture",
    "unknown",
)

EXECUTION_MODES: tuple[str, ...] = ("cli", "github_agent", "ide", "api", "fixture")

COST_MODELS: tuple[str, ...] = ("known", "estimated", "unknown")

_DEFAULT_CAPABILITIES: tuple[str, ...] = (
    "read_repo",
    "edit_files",
    "run_tests",
    "open_pr",
    "use_tools",
)


class AgentRegistryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Agent:
    agent_id: str
    provider: str
    display_name: str
    execution_mode: str
    capabilities: tuple[str, ...]
    cost_model: str
    preset: str = ""
    required_tool: str = ""
    required_env: tuple[str, ...] = ()
    risk_notes: tuple[str, ...] = ()
    public_safe: bool = True

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["capabilities"] = list(self.capabilities)
        data["required_env"] = list(self.required_env)
        data["risk_notes"] = list(self.risk_notes)
        return data


@dataclass(frozen=True, slots=True)
class _KnownAgent:
    provider: str
    display_name: str
    execution_mode: str
    cost_model: str
    preset: str = ""
    required_tool: str = ""
    required_env: tuple[str, ...] = ()
    risk_notes: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = _DEFAULT_CAPABILITIES


_KNOWN: dict[str, _KnownAgent] = {
    "claude-code": _KnownAgent(
        "anthropic", "Claude Code", "cli", "estimated",
        preset="claude", required_tool="claude", required_env=("ANTHROPIC_API_KEY",)),
    "codex": _KnownAgent(
        "openai", "Codex", "cli", "estimated",
        preset="codex", required_tool="codex", required_env=("CODEX_API_KEY",)),
    "cursor": _KnownAgent(
        "cursor", "Cursor", "cli", "estimated",
        preset="cursor", required_tool="cursor-agent", required_env=("CURSOR_API_KEY",),
        risk_notes=("cli beta; direct edits with --force",)),
    "copilot": _KnownAgent(
        "github", "GitHub Copilot", "github_agent", "unknown",
        required_tool="gh", required_env=("GITHUB_TOKEN",),
        risk_notes=("github-hosted agent; runs outside local sandbox",)),
    "openhands": _KnownAgent(
        "openhands", "OpenHands", "cli", "estimated",
        preset="openhands", required_tool="openhands", required_env=()),
    "internal": _KnownAgent(
        "internal", "Internal Agent", "api", "unknown",
        required_tool="", required_env=()),
    "fixture-good": _KnownAgent(
        "fixture", "Fixture (reliable)", "fixture", "known",
        risk_notes=("deterministic fixture agent for tests and demos",)),
    "fixture-risky": _KnownAgent(
        "fixture", "Fixture (risky)", "fixture", "known",
        risk_notes=("deterministic risky fixture agent for early-warning demos",)),
}

KNOWN_AGENT_IDS: tuple[str, ...] = tuple(_KNOWN)


def _agent_uid(name: str) -> str:
    return f"agent_{hashlib.sha256(name.encode('utf-8')).hexdigest()[:10]}"


def build_agent(name: str) -> Agent:
    """Build an :class:`Agent` from a known agent name."""
    known = _KNOWN.get(name)
    if known is None:
        return Agent(
            agent_id=_agent_uid(name),
            provider="unknown",
            display_name=name,
            execution_mode="fixture",
            capabilities=_DEFAULT_CAPABILITIES,
            cost_model="unknown",
            risk_notes=("unrecognized agent; treated as unknown provider",),
        )
    return Agent(
        agent_id=name,
        provider=known.provider,
        display_name=known.display_name,
        execution_mode=known.execution_mode,
        capabilities=known.capabilities,
        cost_model=known.cost_model,
        preset=known.preset,
        required_tool=known.required_tool,
        required_env=known.required_env,
        risk_notes=known.risk_notes,
    )


def agent_from_dict(raw: dict[str, object]) -> Agent:
    return Agent(
        agent_id=str(raw["agent_id"]),
        provider=str(raw.get("provider", "unknown")),
        display_name=str(raw.get("display_name", "")),
        execution_mode=str(raw.get("execution_mode", "fixture")),
        capabilities=tuple(str(x) for x in cast("list[object]", raw.get("capabilities", []))),
        cost_model=str(raw.get("cost_model", "unknown")),
        preset=str(raw.get("preset", "")),
        required_tool=str(raw.get("required_tool", "")),
        required_env=tuple(str(x) for x in cast("list[object]", raw.get("required_env", []))),
        risk_notes=tuple(str(x) for x in cast("list[object]", raw.get("risk_notes", []))),
        public_safe=bool(raw.get("public_safe", True)),
    )


def validate_agent(agent: Agent) -> list[str]:
    errors: list[str] = []
    if agent.provider not in PROVIDERS:
        errors.append(f"unknown provider: {agent.provider}")
    if agent.execution_mode not in EXECUTION_MODES:
        errors.append(f"unknown execution_mode: {agent.execution_mode}")
    if agent.cost_model not in COST_MODELS:
        errors.append(f"unknown cost_model: {agent.cost_model}")
    return errors


@dataclass(frozen=True, slots=True)
class AgentRegistry:
    agents: tuple[Agent, ...] = ()

    def register(self, name: str) -> AgentRegistry:
        agent = build_agent(name)
        kept = tuple(a for a in self.agents if a.agent_id != agent.agent_id)
        return AgentRegistry(agents=(*kept, agent))

    def get(self, agent_id: str) -> Agent | None:
        for agent in self.agents:
            if agent.agent_id == agent_id:
                return agent
        return None

    def to_dict(self) -> dict[str, object]:
        return {"count": len(self.agents), "agents": [a.to_dict() for a in self.agents]}


def registry_from_dict(raw: dict[str, object] | None) -> AgentRegistry:
    if not isinstance(raw, dict):
        return AgentRegistry()
    items = cast("list[dict[str, object]]", raw.get("agents", []))
    return AgentRegistry(agents=tuple(agent_from_dict(item) for item in items))


@dataclass(frozen=True, slots=True)
class AgentHealth:
    agent_id: str
    execution_mode: str
    tool_available: bool
    env_present: tuple[str, ...]
    env_missing: tuple[str, ...]
    status: str
    note: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["env_present"] = list(self.env_present)
        data["env_missing"] = list(self.env_missing)
        return data


def doctor(agent: Agent, *, env: dict[str, str] | None = None) -> AgentHealth:
    """Report agent readiness. Fixture agents are always ready; real tools may be missing."""
    import os

    environment = env if env is not None else dict(os.environ)
    if agent.execution_mode == "fixture":
        return AgentHealth(
            agent.agent_id, agent.execution_mode, True, (), (), "ready",
            "fixture agent requires no external tools",
        )
    tool_ok = (not agent.required_tool) or shutil.which(agent.required_tool) is not None
    present = tuple(name for name in agent.required_env if environment.get(name))
    missing = tuple(name for name in agent.required_env if not environment.get(name))
    if tool_ok and not missing:
        status, note = "ready", "tool and credentials available"
    elif not tool_ok:
        status = "tool_missing"
        note = (f"install the '{agent.required_tool}' CLI to run this agent "
                "(fixture mode still works)")
    else:
        status = "credentials_missing"
        note = f"set {', '.join(missing)} to run this agent (fixture mode still works)"
    return AgentHealth(
        agent.agent_id, agent.execution_mode, tool_ok, present, missing, status, note,
    )


def explain_agent(agent: Agent) -> str:
    return (
        f"{agent.display_name} ({agent.agent_id}): provider {agent.provider}, "
        f"execution {agent.execution_mode}, cost {agent.cost_model}. "
        f"Capabilities: {', '.join(agent.capabilities)}."
    )
