"""Execute configured verification steps and preserve their outcomes."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from codetrials.runtime import CommandResult, CommandRunner
from codetrials.schemas import VerificationConfig

_HIDDEN_PLACEHOLDER = "[hidden verification output omitted]"


@dataclass(frozen=True, slots=True)
class VerificationResult:
    name: str
    required: bool
    weight: float
    command: CommandResult
    expected: str = "pass"
    visibility: str = "public"

    @property
    def passed(self) -> bool:
        return self.command.succeeded

    @property
    def meets_expectation(self) -> bool:
        """Whether the observed outcome matches the configured expectation."""
        if self.expected == "fail":
            # Negative controls require the test-failure exit convention.
            # A timeout, launch error, signal or empty suite proves nothing.
            return self.command.exit_code == 1 and not self.command.timed_out
        return self.command.succeeded

    @property
    def hidden(self) -> bool:
        return self.visibility == "hidden"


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
            expected=step.expected,
            visibility=step.visibility,
        )


def redact_hidden_output(
    verification: VerificationResult, *, reveal_hidden_output: bool
) -> CommandResult:
    """Omit stdout/stderr for hidden checks unless reporting reveals them."""
    command = verification.command
    if not verification.hidden or reveal_hidden_output:
        return command
    return replace(command, stdout=_HIDDEN_PLACEHOLDER, stderr=_HIDDEN_PLACEHOLDER)
