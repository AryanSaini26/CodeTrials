"""Execute configured verification steps and preserve their outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.runtime import CommandResult, CommandRunner
from codetrials.schemas import VerificationConfig


@dataclass(frozen=True, slots=True)
class VerificationResult:
    name: str
    required: bool
    weight: float
    command: CommandResult

    @property
    def passed(self) -> bool:
        return self.command.succeeded


class VerificationEngine:
    def __init__(self, runner: CommandRunner | None = None) -> None:
        self.runner = runner or CommandRunner()

    def run(
        self,
        steps: tuple[VerificationConfig, ...],
        *,
        cwd: Path,
        default_timeout_seconds: int,
    ) -> tuple[VerificationResult, ...]:
        """Run every verification step, preserving optional failures as evidence."""
        results: list[VerificationResult] = []
        for step in steps:
            results.append(
                self.run_step(
                    step,
                    cwd=cwd,
                    default_timeout_seconds=default_timeout_seconds,
                )
            )
        return tuple(results)

    def run_step(
        self,
        step: VerificationConfig,
        *,
        cwd: Path,
        default_timeout_seconds: int,
    ) -> VerificationResult:
        """Run one step so orchestration can trace its persistence boundaries."""
        command = self.runner.run(
            step.command,
            cwd=cwd,
            timeout_seconds=step.timeout_seconds or default_timeout_seconds,
        )
        return VerificationResult(
            name=step.name,
            required=step.required,
            weight=step.weight,
            command=command,
        )
