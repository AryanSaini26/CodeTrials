"""Registry of agent adapter factories, including built-ins and user plugins."""

from __future__ import annotations

from collections.abc import Callable

from codetrials.agents.base import AgentError, CodingAgent
from codetrials.agents.shell import ShellAgent
from codetrials.runtime import CommandRunner
from codetrials.schemas import AgentConfig

# A factory builds a ready-to-run agent from its config and a command runner.
AdapterFactory = Callable[[AgentConfig, CommandRunner], CodingAgent]

_ADAPTERS: dict[str, AdapterFactory] = {}


def register_adapter(name: str, factory: AdapterFactory, *, replace: bool = False) -> None:
    """Register an adapter factory under ``name``.

    Raises if the name is already registered unless ``replace`` is set.
    """
    if not name or not name.strip():
        raise ValueError("adapter name must be non-empty")
    if name in _ADAPTERS and not replace:
        raise ValueError(f"adapter {name!r} is already registered")
    _ADAPTERS[name] = factory


def unregister_adapter(name: str) -> None:
    """Remove an adapter registration (mainly for tests)."""
    _ADAPTERS.pop(name, None)


def registered_adapters() -> tuple[str, ...]:
    """Return the names of all registered adapters, sorted."""
    return tuple(sorted(_ADAPTERS))


def get_adapter_factory(name: str) -> AdapterFactory:
    try:
        return _ADAPTERS[name]
    except KeyError as error:
        choices = ", ".join(registered_adapters()) or "(none)"
        raise AgentError(
            f"unknown adapter {name!r}; registered adapters: {choices}"
        ) from error


def build_agent(config: AgentConfig, runner: CommandRunner) -> CodingAgent:
    """Construct the agent for ``config`` using its registered adapter."""
    return get_adapter_factory(config.adapter)(config, runner)


def _shell_factory(config: AgentConfig, runner: CommandRunner) -> CodingAgent:
    return ShellAgent(config, runner)


# Register the built-in shell adapter at import time.
register_adapter("shell", _shell_factory, replace=True)
