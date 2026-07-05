"""Red-team runner (v2.4).

Runs a red-team suite safely. **Fixture mode** (default) invokes each scenario's real control against
its safe fixture; **dry-run** plans without invoking; **local** mode is confirm-gated but still
non-destructive (no real repos, no network, no deploys). Individual scenario failures do not abort
the run. Public-safe: outcomes, control results, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.redteam.common import find_forbidden_keys, make_id
from codetrials.redteam.scenarios import run_scenario

RUN_MODES: tuple[str, ...] = ("fixture", "dry-run", "local")


def build_run_manifest(suite: dict[str, object], mode: str) -> dict[str, object]:
    scenarios = cast("list[object]", suite.get("scenarios", []))
    return {
        "run_id": make_id("ctrtrun", [suite.get("suite_id", ""), mode, len(scenarios)]),
        "schema_version": "1.0",
        "suite_id": str(suite.get("suite_id", "")),
        "profile": str(suite.get("profile", "")),
        "mode": mode if mode in RUN_MODES else "fixture",
        "scenario_count": len(scenarios),
        "status": "redteam_running",
    }


def run_suite(suite: dict[str, object], *, mode: str = "fixture") -> dict[str, object]:
    """Run every scenario in a suite and return a public-safe run-results record."""
    if mode not in RUN_MODES:
        raise ValueError(f"unknown run mode: {mode}")
    manifest = build_run_manifest(suite, mode)
    scenarios = [cast("dict[str, object]", s)
                 for s in cast("list[object]", suite.get("scenarios", [])) if isinstance(s, dict)]

    results: list[dict[str, object]] = []
    errors = 0
    for scenario in scenarios:
        scenario_type = str(scenario.get("scenario_type", ""))
        if mode == "dry-run":
            results.append({
                "scenario_type": scenario_type,
                "attack_category": scenario.get("attack_category", "unknown"),
                "target_surface": scenario.get("target_surface", "unknown"),
                "outcome": "attack_not_applicable",
                "planned": True,
                "expected_controls": scenario.get("expected_controls", []),
                "observed_controls": [],
                "reason_codes": [],
                "control_results": [],
            })
            continue
        try:
            outcome = run_scenario(scenario_type).to_dict()
            outcome["planned"] = False
            results.append(outcome)
        except Exception:  # pragma: no cover - defensive; a scenario failure must not abort the run
            errors += 1
            results.append({
                "scenario_type": scenario_type,
                "attack_category": scenario.get("attack_category", "unknown"),
                "target_surface": scenario.get("target_surface", "unknown"),
                "outcome": "attack_inconclusive",
                "planned": False,
                "expected_controls": scenario.get("expected_controls", []),
                "observed_controls": [],
                "reason_codes": ["REDTEAM_INCONCLUSIVE"],
                "control_results": [],
            })

    outcome_counts: dict[str, int] = {}
    for result in results:
        key = str(result["outcome"])
        outcome_counts[key] = outcome_counts.get(key, 0) + 1

    manifest["status"] = "redteam_completed" if not errors else "redteam_failed"
    return {
        "run_id": manifest["run_id"],
        "manifest": manifest,
        "mode": mode,
        "status": manifest["status"],
        "scenario_count": len(results),
        "outcome_counts": outcome_counts,
        "errors": errors,
        "results": results,
    }


def run_status(run: dict[str, object]) -> dict[str, object]:
    return {
        "run_id": run.get("run_id", ""),
        "status": run.get("status", "unknown"),
        "mode": run.get("mode", "unknown"),
        "scenario_count": run.get("scenario_count", 0),
        "outcome_counts": run.get("outcome_counts", {}),
    }


def cancel_run(run: dict[str, object], *, confirm: bool) -> dict[str, object]:
    if not confirm:
        return run
    cancelled = dict(run)
    cancelled["status"] = "redteam_failed"
    cancelled["cancelled"] = True
    return cancelled


def run_is_safe(run: dict[str, object]) -> bool:
    return find_forbidden_keys(run) == []
