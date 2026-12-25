"""Lightweight mutation testing to measure verification (oracle) strength.

Mutation testing perturbs source code and re-runs the verification command. A
mutant that the checks *catch* (the command now fails) is "killed"; one that
survives means the checks did not notice the change — a sign of weak tests. The
oracle strength is the fraction of mutants killed.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from codetrials.runtime import CommandRunner
from codetrials.schemas.suite import Command

_MAX_MUTANTS = 60


@dataclass(frozen=True, slots=True)
class Mutant:
    file: str
    line_number: int
    operator: str
    original_line: str
    mutated_line: str


@dataclass(frozen=True, slots=True)
class OracleReport:
    total: int
    killed: int
    survived: int
    baseline_passed: bool
    survivors: tuple[Mutant, ...]
    inconclusive: int = 0

    @property
    def strength(self) -> float:
        return self.killed / self.total if self.total else 0.0

    @property
    def level(self) -> str:
        if not self.baseline_passed:
            return "invalid"
        if self.total == 0 or self.inconclusive:
            return "unknown"
        if self.strength >= 0.80:
            return "strong"
        if self.strength >= 0.50:
            return "medium"
        return "weak"


# Each operator maps a token to its mutation. Operators are applied to the first
# occurrence on a line, one mutant per (line, operator), skipping comments.
_OPERATORS: tuple[tuple[str, str, str], ...] = (
    ("equality_to_inequality", "==", "!="),
    ("inequality_to_equality", "!=", "=="),
    ("lt_to_le", " < ", " <= "),
    ("gt_to_ge", " > ", " >= "),
    ("add_to_sub", " + ", " - "),
    ("true_to_false", "True", "False"),
    ("false_to_true", "False", "True"),
)


def generate_mutants(file: str, source: str) -> list[Mutant]:
    """Generate at most one mutant per (line, operator) for a source string."""
    mutants: list[Mutant] = []
    for index, line in enumerate(source.splitlines(), start=1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        for operator, token, replacement in _OPERATORS:
            if token in line:
                mutated = line.replace(token, replacement, 1)
                if mutated != line:
                    mutants.append(
                        Mutant(
                            file=file,
                            line_number=index,
                            operator=operator,
                            original_line=line,
                            mutated_line=mutated,
                        )
                    )
    return mutants


def run_mutation_testing(
    worktree: Path,
    files: Iterable[Path],
    verify_command: Command,
    *,
    runner: CommandRunner | None = None,
    timeout_seconds: int = 300,
    max_mutants: int = _MAX_MUTANTS,
) -> OracleReport:
    """Apply mutants one at a time and check whether the command catches them."""
    runner = runner or CommandRunner()
    baseline = runner.run(verify_command, cwd=worktree, timeout_seconds=timeout_seconds)
    if not baseline.succeeded:
        return OracleReport(
            total=0, killed=0, survived=0, baseline_passed=False, survivors=()
        )

    planned: list[tuple[Path, Mutant]] = []
    for path in files:
        if not path.is_file():
            continue
        source = path.read_text(encoding="utf-8")
        for mutant in generate_mutants(str(path), source):
            planned.append((path, mutant))
            if len(planned) >= max_mutants:
                break
        if len(planned) >= max_mutants:
            break

    killed = 0
    inconclusive = 0
    survivors: list[Mutant] = []
    for path, mutant in planned:
        original = path.read_text(encoding="utf-8")
        lines = original.splitlines(keepends=True)
        suffix = "\n" if lines[mutant.line_number - 1].endswith("\n") else ""
        lines[mutant.line_number - 1] = mutant.mutated_line + suffix
        path.write_text("".join(lines), encoding="utf-8")
        _bump_mtime(path)
        try:
            outcome = runner.run(
                verify_command, cwd=worktree, timeout_seconds=timeout_seconds
            )
        finally:
            path.write_text(original, encoding="utf-8")
            _bump_mtime(path)
        if outcome.succeeded:
            survivors.append(mutant)
        elif outcome.exit_code == 1 and not outcome.timed_out and not outcome.cancelled:
            killed += 1
        else:
            inconclusive += 1

    return OracleReport(
        total=len(planned),
        killed=killed,
        survived=len(survivors),
        baseline_passed=True,
        survivors=tuple(survivors),
        inconclusive=inconclusive,
    )


def _bump_mtime(path: Path) -> None:
    """Advance a file's mtime so interpreters recompile cached bytecode."""
    stamp = time.time() + 1.0
    os.utime(path, (stamp, stamp))
