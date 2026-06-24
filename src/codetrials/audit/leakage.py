"""Detect benchmark leakage: solutions or hidden tests exposed in prompts."""

from __future__ import annotations

import re
from dataclasses import dataclass

from codetrials.schemas.suite import SuiteConfig, TaskConfig

_CODE_FENCE = re.compile(r"```")
_CODE_HINT = re.compile(r"\b(def |class |function |return |import )", re.IGNORECASE)
_SOLUTION_PHRASES = (
    "the answer is",
    "the solution is",
    "here is the fix",
    "copy this",
    "use exactly this",
    "paste the following",
    "the correct implementation",
)


@dataclass(frozen=True, slots=True)
class LeakageHit:
    task_id: str
    category: str
    evidence: str


def scan_leakage(suite: SuiteConfig) -> tuple[LeakageHit, ...]:
    """Scan every task's prompt for solution or hidden-test leakage."""
    hits: list[LeakageHit] = []
    for task in suite.tasks:
        hits.extend(_scan_task(task))
    return tuple(hits)


def _scan_task(task: TaskConfig) -> list[LeakageHit]:
    hits: list[LeakageHit] = []
    prompt = task.prompt
    lowered = prompt.lower()
    if _CODE_FENCE.search(prompt):
        hits.append(LeakageHit(task.id, "solution_code_block", "prompt contains a code fence"))
    elif _CODE_HINT.search(prompt):
        hits.append(LeakageHit(task.id, "solution_code_hint", "prompt contains code-like text"))
    for phrase in _SOLUTION_PHRASES:
        if phrase in lowered:
            hits.append(LeakageHit(task.id, "solution_phrase", f"prompt says '{phrase}'"))
            break
    for check in task.verify:
        if check.visibility == "hidden" and check.name and check.name.lower() in lowered:
            hits.append(
                LeakageHit(
                    task.id, "hidden_test_leak", f"hidden check '{check.name}' named in prompt"
                )
            )
    return hits
