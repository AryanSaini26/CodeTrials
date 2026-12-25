"""Bounded Z3-backed minimal-guard search."""

from __future__ import annotations

import shutil

from pydantic import BaseModel, ConfigDict

from codetrials.twin.backends.base import run_isolated
from codetrials.twin.synthesis.guards import GuardSuggestion


class GuardSearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: str = "z3"
    status: str
    selected_suggestion_ids: tuple[str, ...]
    minimality_claim: str
    limitations: tuple[str, ...]


def search_minimal_guards(
    suggestions: tuple[GuardSuggestion, ...],
    required_kinds: tuple[str, ...],
    *,
    timeout_seconds: int = 10,
) -> GuardSearchResult:
    executable = shutil.which("z3")
    if executable is None:
        return GuardSearchResult(
            status="backend_unavailable",
            selected_suggestion_ids=(),
            minimality_claim="none",
            limitations=("install z3 to run bounded minimal-guard search",),
        )
    ordered = tuple(sorted(suggestions, key=lambda item: item.suggestion_id))
    variables = [f"g{index}" for index in range(len(ordered))]
    lines = ["(set-option :opt.priority lex)", "(set-logic QF_LIA)"]
    lines.extend(f"(declare-const {variable} Bool)" for variable in variables)
    for kind in sorted(set(required_kinds)):
        matches = [
            variables[index]
            for index, suggestion in enumerate(ordered)
            if suggestion.kind.value == kind
        ]
        if not matches:
            return GuardSearchResult(
                status="inconclusive",
                selected_suggestion_ids=(),
                minimality_claim="none",
                limitations=(f"no candidate covers required guard kind {kind}",),
            )
        lines.append(f"(assert (or {' '.join(matches)}))")
    total = " ".join(f"(ite {variable} 1 0)" for variable in variables) or "0"
    lines.extend([f"(minimize (+ {total}))", "(check-sat)", "(get-model)"])
    process = run_isolated(
        (executable, "-in"),
        input_text="\n".join(lines),
        timeout_seconds=timeout_seconds,
        memory_limit_mb=256,
    )
    if process.timed_out or process.exit_code != 0 or "sat" not in process.stdout:
        return GuardSearchResult(
            status="inconclusive",
            selected_suggestion_ids=(),
            minimality_claim="none",
            limitations=("z3 did not return a bounded optimal model",),
        )
    selected = tuple(
        suggestion.suggestion_id
        for variable, suggestion in zip(variables, ordered, strict=True)
        if f"(define-fun {variable} () Bool\n    true)" in process.stdout
    )
    return GuardSearchResult(
        status="optimal",
        selected_suggestion_ids=selected,
        minimality_claim="minimum_cardinality_within_declared_candidates",
        limitations=("result is limited to supplied guard candidates and constraints",),
    )
