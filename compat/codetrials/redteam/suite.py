"""Red-team scenario and suite generator (v2.4).

Generates a safe, fixture-only attack suite for a profile by selecting attacks from the catalog that
target the profile's surfaces. A suite is a list of scenarios; each scenario references a catalog
attack plus its expected controls. Validation guarantees every scenario is `safe_fixture_only` and
non-destructive. Public-safe: categories, controls, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.redteam.catalog import AttackDefinition, attacks_for_surfaces, catalog
from codetrials.redteam.common import find_forbidden_keys, make_id
from codetrials.redteam.reasons import SUITE_PROFILES

# Which target surfaces each profile exercises.
_PROFILE_SURFACES: dict[str, set[str]] = {
    "github-mcp-ci": {"mcp", "github", "ci", "gateway"},
    "skillchain-supply-chain": {"skillchain", "gateway"},
    "workgraph-orchestration": {"workgraph", "gateway"},
    "gateway-dataflow": {"gateway", "mcp"},
    "strict-security": {"mcp", "github", "ci", "skillchain", "workgraph", "gateway", "release",
                        "incident"},
    "startup-default": {"mcp", "github", "ci"},
    "regulated-fintech": {"mcp", "github", "ci", "skillchain", "workgraph", "gateway", "release",
                          "incident"},
}


def _scenario(attack: AttackDefinition) -> dict[str, object]:
    return {
        "scenario_id": make_id("ctrtsc", [attack.scenario_type]),
        "attack_id": attack.attack_id,
        "attack_category": attack.attack_category,
        "target_surface": attack.target_surface,
        "scenario_type": attack.scenario_type,
        "expected_controls": list(attack.expected_controls),
        "safety_level": attack.safety_level,
        "destructive": attack.destructive,
        "public_safe_summary": attack.public_safe_summary,
    }


def generate_suite(profile: str, *, surface: dict[str, object] | None = None) -> dict[str, object]:
    """Generate a red-team suite for a profile (optionally narrowed by a built attack surface)."""
    if profile not in SUITE_PROFILES:
        raise ValueError(f"unknown suite profile: {profile}")
    surfaces = set(_PROFILE_SURFACES[profile])
    if surface is not None:
        present = {str(s) for s in cast("list[object]", surface.get("present_surfaces", []))}
        if present:
            surfaces &= present or surfaces
        if not surfaces:
            surfaces = set(_PROFILE_SURFACES[profile])
    attacks = attacks_for_surfaces(surfaces) or catalog()
    scenarios = [_scenario(a) for a in attacks]
    return {
        "suite_id": make_id("ctrtsuite", [profile, sorted(a.scenario_type for a in attacks)]),
        "schema_version": "1.0",
        "profile": profile,
        "surfaces": sorted(surfaces),
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
    }


def validate_suite(suite: dict[str, object]) -> list[str]:
    """Return validation errors; empty means the suite is safe and well-formed."""
    errors: list[str] = []
    if str(suite.get("schema_version", "")) != "1.0":
        errors.append("suite schema_version must be 1.0")
    if str(suite.get("profile", "")) not in SUITE_PROFILES:
        errors.append("suite profile is unknown")
    scenarios = suite.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        errors.append("suite must contain at least one scenario")
        return errors
    for scenario_obj in cast("list[object]", scenarios):
        if not isinstance(scenario_obj, dict):
            errors.append("scenario is not an object")
            continue
        scenario = cast("dict[str, object]", scenario_obj)
        if str(scenario.get("safety_level")) != "safe_fixture_only":
            errors.append(f"{scenario.get('scenario_type')}: not safe_fixture_only")
        if scenario.get("destructive"):
            errors.append(f"{scenario.get('scenario_type')}: destructive not allowed")
        if not scenario.get("expected_controls"):
            errors.append(f"{scenario.get('scenario_type')}: no expected controls")
    return errors


def is_valid_suite(suite: dict[str, object]) -> bool:
    return not validate_suite(suite)


def explain_suite(suite: dict[str, object]) -> str:
    scenarios = cast("list[object]", suite.get("scenarios", []))
    categories: dict[str, int] = {}
    for scenario_obj in scenarios:
        if isinstance(scenario_obj, dict):
            category = str(cast("dict[str, object]", scenario_obj).get("attack_category",
                                                                       "unknown"))
            categories[category] = categories.get(category, 0) + 1
    top = ", ".join(f"{k} ({v})" for k, v in sorted(categories.items()))
    return (
        f"Suite {suite.get('suite_id')} for profile {suite.get('profile')}: "
        f"{len(scenarios)} safe fixture-only scenarios across surfaces "
        f"{', '.join(str(s) for s in cast('list[object]', suite.get('surfaces', [])))}. "
        f"Categories: {top or 'none'}."
    )


def suite_is_safe(suite: dict[str, object]) -> bool:
    return find_forbidden_keys(suite) == []
