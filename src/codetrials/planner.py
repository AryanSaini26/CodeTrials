"""Expand suite configuration into deterministic task-agent runs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.schemas import AgentConfig, SuiteConfig, TaskConfig, VerificationConfig
from codetrials.schemas.suite import Command, ProbeConfig, RiskPolicyConfig


class PlanningError(ValueError):
    """Raised when a requested execution plan cannot be constructed."""


@dataclass(frozen=True, slots=True)
class PlannedRun:
    agent: AgentConfig
    task: TaskConfig
    repository_path: Path
    base_ref: str
    timeout_seconds: int
    setup: tuple[Command, ...]
    verify: tuple[VerificationConfig, ...]
    risk_policy: RiskPolicyConfig
    attempt: int = 1
    baseline_verify: tuple[VerificationConfig, ...] = ()
    reference_ref: str | None = None
    reveal_hidden_output: bool = False
    differential_probes: tuple[ProbeConfig, ...] = ()


def build_plan(
    suite: SuiteConfig,
    *,
    suite_path: Path,
    selected_agents: tuple[str, ...] = (),
    attempts_override: int | None = None,
) -> tuple[PlannedRun, ...]:
    """Build the stable agent-major, task-minor execution matrix."""
    requested = set(selected_agents)
    known = {agent.name for agent in suite.agents}
    unknown = sorted(requested - known)
    if unknown:
        raise PlanningError(f"unknown agent(s): {', '.join(unknown)}")

    repository_path = (suite_path.parent / suite.repo.path).resolve()
    agents = [agent for agent in suite.agents if not requested or agent.name in requested]
    if attempts_override is not None and attempts_override < 1:
        raise PlanningError("attempts override must be positive")
    return tuple(
        PlannedRun(
            agent=agent,
            task=task,
            repository_path=repository_path,
            base_ref=task.base_ref or suite.repo.default_base_ref,
            timeout_seconds=task.timeout_seconds or suite.defaults.timeout_seconds,
            setup=tuple([*suite.defaults.setup, *task.setup]),
            verify=tuple([*suite.defaults.verify, *task.verify]),
            risk_policy=suite.defaults.risk_policy,
            attempt=attempt,
            baseline_verify=tuple(task.baseline_verify),
            reference_ref=task.reference_ref,
            reveal_hidden_output=suite.reporting.reveal_hidden_output,
            differential_probes=(
                tuple(task.differential.probes) if task.differential else ()
            ),
        )
        for agent in agents
        for task in suite.tasks
        for attempt in range(
            1,
            (attempts_override or task.attempts or suite.defaults.attempts) + 1,
        )
    )
