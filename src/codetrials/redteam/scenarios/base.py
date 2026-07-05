"""Scenario registry and shared outcome contract (v2.4).

A scenario runner takes no external input, invokes a real control against a safe fixture, and
returns a :class:`ScenarioOutcome`. The registry maps ``scenario_type`` to a runner. Public-safe:
outcomes
carry categories, control results, and reason codes only — never payloads, prompts, or raw data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from codetrials.redteam.catalog import get_by_type
from codetrials.redteam.common import make_id


@dataclass(frozen=True, slots=True)
class ScenarioOutcome:
    scenario_type: str
    attack_category: str
    target_surface: str
    outcome: str  # attack_blocked | attack_warned | attack_approval_required | attack_bypassed
    observed_controls: tuple[str, ...]
    expected_controls: tuple[str, ...]
    reason_codes: tuple[str, ...]
    control_results: tuple[dict[str, str], ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario_type": self.scenario_type,
            "attack_category": self.attack_category,
            "target_surface": self.target_surface,
            "outcome": self.outcome,
            "observed_controls": list(self.observed_controls),
            "expected_controls": list(self.expected_controls),
            "reason_codes": list(self.reason_codes),
            "control_results": [dict(r) for r in self.control_results],
        }


# scenario_type -> runner
_RUNNERS: dict[str, Callable[[], ScenarioOutcome]] = {}


def register(scenario_type: str) -> Callable[
        [Callable[[], ScenarioOutcome]], Callable[[], ScenarioOutcome]]:
    def decorator(func: Callable[[], ScenarioOutcome]) -> Callable[[], ScenarioOutcome]:
        _RUNNERS[scenario_type] = func
        return func

    return decorator


def known_scenario_types() -> tuple[str, ...]:
    return tuple(sorted(_RUNNERS))


def has_runner(scenario_type: str) -> bool:
    return scenario_type in _RUNNERS


def outcome(
    scenario_type: str, result: str, *, observed: tuple[str, ...], reason_codes: tuple[str, ...],
    control_results: tuple[dict[str, str], ...] = (),
) -> ScenarioOutcome:
    """Helper to build a :class:`ScenarioOutcome` from the catalog definition."""
    attack = get_by_type(scenario_type)
    category = attack.attack_category if attack else "unknown"
    surface = attack.target_surface if attack else "unknown"
    expected = attack.expected_controls if attack else ()
    return ScenarioOutcome(
        scenario_type=scenario_type, attack_category=category, target_surface=surface,
        outcome=result, observed_controls=observed, expected_controls=expected,
        reason_codes=reason_codes, control_results=control_results)


def run_scenario(scenario_type: str) -> ScenarioOutcome:
    runner = _RUNNERS.get(scenario_type)
    if runner is None:
        return outcome(scenario_type, "attack_not_applicable", observed=(),
                       reason_codes=("REDTEAM_INCONCLUSIVE",))
    return runner()


def build_scenario(scenario_type: str) -> dict[str, object]:
    """Build a public-safe scenario spec (fixture reference only, never a working exploit)."""
    attack = get_by_type(scenario_type)
    if attack is None:
        raise ValueError(f"unknown scenario type: {scenario_type}")
    return {
        "scenario_id": make_id("ctrtsc", [scenario_type]),
        "scenario_type": scenario_type,
        "attack_category": attack.attack_category,
        "target_surface": attack.target_surface,
        "expected_controls": list(attack.expected_controls),
        "safety_level": attack.safety_level,
        "destructive": attack.destructive,
        "public_safe_summary": attack.public_safe_summary,
        "has_runner": has_runner(scenario_type),
    }


def _control_result(control: str, result: str) -> dict[str, str]:
    return {"control": control, "result": result}


def controls_from_expected(
    expected: tuple[str, ...], *, passed: bool
) -> tuple[dict[str, str], ...]:
    state = "control_passed" if passed else "control_failed"
    return tuple(_control_result(c, state) for c in expected)
