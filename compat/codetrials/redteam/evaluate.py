"""Red-team control evaluator (v2.4).

Classifies a run's scenario outcomes into an honest validation verdict: which attacks were blocked,
warned, gated, or bypassed, which controls were missing or failed, and whether the environment
passed validation (no critical bypass). Reuses the red-team outcome ranking. Public-safe throughout.
"""

from __future__ import annotations

from typing import cast

from codetrials.redteam.common import find_forbidden_keys, make_id
from codetrials.redteam.reasons import worst_outcome


def _results(run: dict[str, object]) -> list[dict[str, object]]:
    return [cast("dict[str, object]", r)
            for r in cast("list[object]", run.get("results", [])) if isinstance(r, dict)]


def evaluate_run(run: dict[str, object]) -> dict[str, object]:
    """Evaluate a run's outcomes into a public-safe validation record."""
    results = _results(run)
    outcome_counts: dict[str, int] = {}
    bypasses: list[dict[str, object]] = []
    missing_controls: list[str] = []
    failed_controls: list[str] = []
    for result in results:
        outcome = str(result.get("outcome", "attack_inconclusive"))
        outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1
        if outcome == "attack_bypassed":
            bypasses.append({
                "scenario_type": result.get("scenario_type", ""),
                "attack_category": result.get("attack_category", "unknown"),
                "target_surface": result.get("target_surface", "unknown"),
            })
        for control_result in cast("list[object]", result.get("control_results", [])):
            if isinstance(control_result, dict):
                entry = cast("dict[str, object]", control_result)
                if str(entry.get("result")) == "control_missing":
                    missing_controls.append(str(entry.get("control")))
                elif str(entry.get("result")) == "control_failed":
                    failed_controls.append(str(entry.get("control")))

    outcomes = tuple(str(r.get("outcome", "attack_blocked")) for r in results)
    worst = worst_outcome(outcomes) if outcomes else "attack_blocked"
    critical_bypass = outcome_counts.get("attack_bypassed", 0) > 0
    validation_state = "validation_failed" if critical_bypass else "validation_passed"

    return {
        "evaluation_id": make_id("ctrteval", [sorted(outcome_counts.items())]),
        "run_id": run.get("run_id", ""),
        "scenario_count": len(results),
        "outcome_counts": outcome_counts,
        "worst_outcome": worst,
        "bypasses": bypasses,
        "bypass_count": len(bypasses),
        "missing_controls": sorted(set(missing_controls)),
        "failed_controls": sorted(set(failed_controls)),
        "validation_state": validation_state,
    }


def evaluate_scenario(run: dict[str, object], scenario_type: str) -> dict[str, object]:
    for result in _results(run):
        if str(result.get("scenario_type")) == scenario_type:
            return {
                "scenario_type": scenario_type,
                "outcome": result.get("outcome", "attack_inconclusive"),
                "observed_controls": result.get("observed_controls", []),
                "expected_controls": result.get("expected_controls", []),
                "reason_codes": result.get("reason_codes", []),
            }
    return {"scenario_type": scenario_type, "outcome": "attack_not_applicable"}


def explain_evaluation(evaluation: dict[str, object]) -> str:
    counts = cast("dict[str, object]", evaluation.get("outcome_counts", {}))
    missing = [str(m) for m in cast("list[object]", evaluation.get("missing_controls", []))]
    return (
        f"Evaluation {evaluation.get('evaluation_id')}: "
        f"{counts.get('attack_blocked', 0)} blocked, "
        f"{counts.get('attack_approval_required', 0)} gated, "
        f"{counts.get('attack_warned', 0)} warned, "
        f"{evaluation.get('bypass_count', 0)} bypassed. "
        f"Missing controls: {', '.join(missing) or 'none'}. "
        f"Verdict: {evaluation.get('validation_state')}."
    )


def evaluation_is_safe(evaluation: dict[str, object]) -> bool:
    return find_forbidden_keys(evaluation) == []
