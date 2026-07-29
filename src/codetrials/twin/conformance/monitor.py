"""Online monitors for selected runtime properties."""

from __future__ import annotations

from collections.abc import Callable

from codetrials.twin.conformance.projection import RuntimeTraceEvent

RuntimePropertyEvaluator = Callable[[RuntimeTraceEvent], tuple[str, ...]]


class OnlinePropertyMonitor:
    def __init__(
        self,
        selected_property_ids: tuple[str, ...],
        evaluate: RuntimePropertyEvaluator,
    ) -> None:
        self._selected = set(selected_property_ids)
        self._evaluate = evaluate
        self._violations: set[str] = set()

    def observe(self, event: RuntimeTraceEvent) -> tuple[str, ...]:
        violations = tuple(
            sorted(set(self._evaluate(event)) & self._selected)
        )
        self._violations.update(violations)
        return violations

    def violated_property_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._violations))
