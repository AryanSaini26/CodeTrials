"""Run differential probes against the reference and agent worktrees."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from codetrials.git.worktree import WorktreeManager
from codetrials.runtime import CommandRunner
from codetrials.schemas.suite import ProbeConfig
from codetrials.verify.differential import ProbeOutcome, compare_probe

if TYPE_CHECKING:
    from codetrials.sandbox.base import Sandbox


@dataclass(frozen=True, slots=True)
class DifferentialResult:
    evaluated: bool
    reference_ref: str | None
    probes: tuple[ProbeOutcome, ...]

    @property
    def divergence_count(self) -> int:
        return sum(probe.diverged for probe in self.probes)

    @property
    def hidden_divergence_count(self) -> int:
        return sum(probe.diverged and probe.hidden for probe in self.probes)


def evaluate_differential(
    *,
    manager: WorktreeManager,
    runner: CommandRunner,
    sandbox: Sandbox | None = None,
    run_id: str,
    reference_ref: str | None,
    agent_worktree: Path,
    probes: tuple[ProbeConfig, ...],
    default_timeout_seconds: int,
    reveal_hidden_output: bool = False,
) -> DifferentialResult:
    """Run each probe on the reference and agent states and compare behaviour."""
    if reference_ref is None or not probes:
        return DifferentialResult(evaluated=False, reference_ref=reference_ref, probes=())

    worktree_id = f"{run_id}-diff-ref"
    reference_worktree = manager.create(worktree_id, reference_ref)
    try:
        outcomes: list[ProbeOutcome] = []
        reference_runner = sandbox.command_runner(reference_worktree) if sandbox else runner
        agent_runner = sandbox.command_runner(agent_worktree) if sandbox else runner
        for probe in probes:
            timeout = probe.timeout_seconds or default_timeout_seconds
            reference_result = reference_runner.run(
                probe.command, cwd=reference_worktree, timeout_seconds=timeout
            )
            agent_result = agent_runner.run(
                probe.command, cwd=agent_worktree, timeout_seconds=timeout
            )
            outcomes.append(
                compare_probe(
                    probe,
                    reference_result,
                    agent_result,
                    reveal_hidden_output=reveal_hidden_output,
                )
            )
    finally:
        manager.cleanup(worktree_id)

    return DifferentialResult(
        evaluated=True,
        reference_ref=reference_ref,
        probes=tuple(outcomes),
    )
