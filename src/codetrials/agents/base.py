"""Common agent adapter protocol and data contracts."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from codetrials.runtime import CommandResult


class AgentError(RuntimeError):
    """Raised when an agent cannot be configured or invoked."""


def _empty_metadata() -> dict[str, str]:
    return {}


@dataclass(frozen=True, slots=True)
class AgentContext:
    run_id: str
    worktree: Path
    task_file: Path
    prompt_file: Path
    timeout_seconds: int


@dataclass(frozen=True, slots=True)
class AgentOutcome:
    command: CommandResult
    metadata: Mapping[str, str] = field(default_factory=_empty_metadata)


class CodingAgent(Protocol):
    @property
    def name(self) -> str: ...

    def run(self, context: AgentContext) -> AgentOutcome: ...
