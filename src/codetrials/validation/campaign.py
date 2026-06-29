"""Validation campaign model and generation.

A campaign groups validation scenarios (by id) for a twin, generated either from imported
scanner findings or by category. Built-in scenario templates cover the MVP validation
classes; generation selects relevant ones. Campaigns are public-safe.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.validation.dsl import Scenario, Step

SCHEMA_VERSION = "1.0"
CAMPAIGN_CATEGORIES: tuple[str, ...] = (
    "broken_access_control", "idor", "sqli", "xss", "command_injection",
    "path_traversal", "ssrf", "dependency_reachability", "supply_chain",
)
SOURCES: tuple[str, ...] = ("findings", "pr", "manual", "intelligence_pack", "category")


def _scenario(
    scenario_id: str, category: str, route_category: str, actors: tuple[str, ...],
    steps: tuple[Step, ...], allowed: tuple[int, ...],
) -> Scenario:
    return Scenario(
        id=scenario_id, category=category, target_route_category=route_category,
        actors=actors, steps=steps, expected_status="denied",
        allowed_statuses=allowed, unsafe_if_status="success", decision_on_failure="block",
    )


def _builtin_scenarios() -> dict[str, list[Scenario]]:
    return {
        "broken_access_control": [
            _scenario("anonymous-access-protected-route", "broken_access_control", "admin",
                      ("anonymous",), (Step("anonymous", "request", None, None),),
                      (401, 403)),
            _scenario("user-access-admin-route", "broken_access_control", "admin",
                      ("user_a",), (Step("user_a", "request", None, None),), (401, 403)),
        ],
        "idor": [
            _scenario("user-a-read-user-b-object", "idor", "user_object",
                      ("user_a", "user_b"),
                      (Step("user_a", "create_object", "document", None),
                       Step("user_b", "read_object", "document", "previous")),
                      (401, 403, 404)),
            _scenario("user-a-update-user-b-object", "idor", "user_object",
                      ("user_a", "user_b"),
                      (Step("user_a", "create_object", "document", None),
                       Step("user_b", "update_object", "document", "previous")),
                      (401, 403, 404)),
        ],
        "sqli": [
            _scenario("sqli-safe-regression", "sqli", "api", ("user_a",),
                      (Step("user_a", "query", None, None),), (400, 403)),
        ],
        "xss": [
            _scenario("xss-safe-regression", "xss", "api", ("user_a",),
                      (Step("user_a", "render", None, None),), (200,)),
        ],
        "command_injection": [
            _scenario("command-injection-safe-mock", "command_injection", "api", ("user_a",),
                      (Step("user_a", "request", None, None),), (400, 403)),
        ],
        "path_traversal": [
            _scenario("path-traversal-local-fake-secret", "path_traversal", "api", ("user_a",),
                      (Step("user_a", "read_file", None, None),), (400, 403, 404)),
        ],
        "ssrf": [
            _scenario("ssrf-local-mock", "ssrf", "api", ("user_a",),
                      (Step("user_a", "fetch_url", None, None),), (400, 403)),
        ],
        "dependency_reachability": [
            _scenario("dependency-reachability-basic", "dependency_reachability", "api",
                      ("service_account",), (Step("service_account", "call_dependency", None,
                                                   None),), (400,)),
        ],
        "supply_chain": [
            _scenario("supply-chain-ci-integrity", "supply_chain", "api", ("service_account",),
                      (Step("service_account", "request", None, None),), (403,)),
        ],
    }


_FINDING_CATEGORY_MAP = {
    "sqli": "sqli", "xss": "xss", "path_traversal": "path_traversal",
    "command_injection": "command_injection", "ssrf": "ssrf",
    "auth": "broken_access_control", "dependency": "dependency_reachability",
}


@dataclass(frozen=True, slots=True)
class Campaign:
    campaign_id: str
    twin_id: str
    source: str
    categories: tuple[str, ...]
    scenario_ids: tuple[str, ...]
    expected_runtime: str
    risk: str
    created_at: str
    scenarios: tuple[Scenario, ...] = ()
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, object]:
        return {
            "campaign_id": self.campaign_id, "schema_version": self.schema_version,
            "twin_id": self.twin_id, "source": self.source,
            "categories": list(self.categories), "scenario_ids": list(self.scenario_ids),
            "expected_runtime": self.expected_runtime, "risk": self.risk,
            "created_at": self.created_at,
            "scenarios": [s.to_dict() for s in self.scenarios],
        }


def _build(twin_id: str, source: str, categories: list[str]) -> Campaign:
    library = _builtin_scenarios()
    scenarios: list[Scenario] = []
    for category in categories:
        scenarios.extend(library.get(category, []))
    scenario_ids = tuple(s.id for s in scenarios)
    seed = f"{twin_id}:{source}:{','.join(sorted(scenario_ids))}"
    runtime = "short" if len(scenarios) <= 3 else "medium" if len(scenarios) <= 8 else "long"
    risk = "high" if any(c in ("idor", "sqli", "command_injection") for c in categories) \
        else "medium"
    return Campaign(
        campaign_id=f"ctcamp_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        twin_id=twin_id, source=source, categories=tuple(categories),
        scenario_ids=scenario_ids, expected_runtime=runtime, risk=risk,
        created_at=datetime.now(UTC).isoformat(), scenarios=tuple(scenarios),
    )


def generate_from_findings(twin_id: str, findings: list[dict[str, object]]) -> Campaign:
    categories: list[str] = []
    for finding in findings:
        mapped = _FINDING_CATEGORY_MAP.get(str(finding.get("category", "")))
        if mapped and mapped not in categories:
            categories.append(mapped)
    if not categories:
        categories = ["broken_access_control"]
    # IDOR scenarios are valuable whenever access-control findings appear.
    if "broken_access_control" in categories and "idor" not in categories:
        categories.append("idor")
    return _build(twin_id, "findings", categories)


def generate_by_category(twin_id: str, category: str) -> Campaign:
    normalized = category.replace("-", "_")
    if normalized not in CAMPAIGN_CATEGORIES:
        normalized = "broken_access_control"
    cats = [normalized]
    if normalized == "broken_access_control":
        cats.append("idor")
    return _build(twin_id, "category", cats)


def validate_campaign(campaign: Campaign) -> list[str]:
    problems: list[str] = []
    if campaign.source not in SOURCES:
        problems.append(f"invalid source: {campaign.source}")
    if not campaign.scenario_ids:
        problems.append("no scenarios")
    for category in campaign.categories:
        if category not in CAMPAIGN_CATEGORIES:
            problems.append(f"invalid category: {category}")
    return problems


def campaign_from_dict(item: dict[str, object]) -> Campaign:
    from codetrials.validation.dsl import parse_scenario

    scenarios = tuple(
        parse_scenario(cast("dict[str, object]", s))
        for s in cast("list[object]", item.get("scenarios", []))
    )
    return Campaign(
        campaign_id=str(item["campaign_id"]), twin_id=str(item.get("twin_id", "")),
        source=str(item.get("source", "manual")),
        categories=tuple(str(c) for c in cast("list[object]", item.get("categories", []))),
        scenario_ids=tuple(str(s) for s in cast("list[object]", item.get("scenario_ids", []))),
        expected_runtime=str(item.get("expected_runtime", "short")),
        risk=str(item.get("risk", "medium")),
        created_at=str(item.get("created_at", "")),
        scenarios=scenarios,
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
    )


def explain_campaign(campaign: Campaign) -> str:
    lines = [
        f"# Campaign {campaign.campaign_id}",
        "",
        f"Twin: {campaign.twin_id} · source: {campaign.source} · risk: {campaign.risk}",
        f"Categories: {', '.join(campaign.categories)}",
        f"Scenarios ({len(campaign.scenario_ids)}): {', '.join(campaign.scenario_ids)}",
        f"Expected runtime: {campaign.expected_runtime}",
        "",
    ]
    return "\n".join(lines)


def _load_findings(repo_root: Path) -> list[dict[str, object]]:
    from codetrials.remediation.store import list_records

    return [cast("dict[str, object]", r) for r in list_records(repo_root, "findings")]
