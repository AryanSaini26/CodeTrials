"""Safe validation DSL.

A small, declarative language for validation scenarios: an actor performs a sequence of safe
*read/create/request* actions against the local twin, and the scenario asserts the secure
behavior (e.g. access denied). The DSL **cannot encode destructive actions** — a guard
rejects any delete/drop/exfiltrate/shell verb. Scenarios are validated and explained without
ever executing anything here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

CATEGORIES: tuple[str, ...] = (
    "broken_access_control", "idor", "sqli", "xss", "command_injection",
    "deserialization", "path_traversal", "ssrf", "dependency_reachability",
    "supply_chain",
)

# Only safe, non-destructive verbs are permitted.
ALLOWED_ACTIONS: tuple[str, ...] = (
    "create_object", "read_object", "update_object", "list_objects",
    "request", "render", "query", "read_file", "fetch_url", "call_dependency",
)

# Verbs that must never appear anywhere in a scenario.
_DESTRUCTIVE = (
    "delete", "drop", "truncate", "destroy", "rm ", "rm -rf", "shutdown", "exfiltrate",
    "wipe", "format", "encrypt_all", "ransom", "shell", "exec(", "system(", "reverse_shell",
)

ALLOWED_STATUSES: tuple[int, ...] = (200, 201, 204, 301, 302, 400, 401, 403, 404, 409, 422)


class DSLError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Step:
    actor: str
    action: str
    object_category: str | None
    object_ref: str | None

    def to_dict(self) -> dict[str, object]:
        return {"as": self.actor, "action": self.action,
                "object_category": self.object_category, "object_ref": self.object_ref}


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    category: str
    target_route_category: str
    actors: tuple[str, ...]
    steps: tuple[Step, ...]
    expected_status: str  # denied | allowed | encoded | blocked
    allowed_statuses: tuple[int, ...]
    unsafe_if_status: str  # success | reflected | reachable
    decision_on_failure: str  # block | require_approval | warn

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id, "category": self.category,
            "target": {"route_category": self.target_route_category},
            "actors": list(self.actors),
            "steps": [s.to_dict() for s in self.steps],
            "expected_secure_behavior": {
                "status": self.expected_status,
                "allowed_statuses": list(self.allowed_statuses),
            },
            "unsafe_if": {"status": self.unsafe_if_status},
            "decision_on_failure": self.decision_on_failure,
        }


def _has_destructive(text: str) -> bool:
    lowered = text.lower()
    return any(verb in lowered for verb in _DESTRUCTIVE)


def parse_scenario(raw: dict[str, object]) -> Scenario:
    if _has_destructive(yaml.safe_dump(raw)):
        raise DSLError("scenario contains a destructive action (forbidden)")
    try:
        target = cast("dict[str, object]", raw.get("target", {}) or {})
        expected = cast("dict[str, object]", raw.get("expected_secure_behavior", {}) or {})
        unsafe = cast("dict[str, object]", raw.get("unsafe_if", {}) or {})
        steps = tuple(
            Step(
                actor=str(s.get("as", "")), action=str(s.get("action", "")),
                object_category=str(s["object_category"]) if s.get("object_category") else None,
                object_ref=str(s["object_ref"]) if s.get("object_ref") else None,
            )
            for s in cast("list[dict[str, object]]", raw.get("steps", []) or [])
        )
        return Scenario(
            id=str(raw["id"]), category=str(raw["category"]),
            target_route_category=str(target.get("route_category", "unknown")),
            actors=tuple(str(a) for a in cast("list[object]", raw.get("actors", []) or [])),
            steps=steps,
            expected_status=str(expected.get("status", "denied")),
            allowed_statuses=tuple(
                int(cast("int", x))
                for x in cast("list[object]", expected.get("allowed_statuses", []) or [])
            ),
            unsafe_if_status=str(unsafe.get("status", "success")),
            decision_on_failure=str(raw.get("decision_on_failure", "block")),
        )
    except KeyError as error:
        raise DSLError(f"missing required field: {error}") from error


def validate_scenario(scenario: Scenario) -> list[str]:
    problems: list[str] = []
    if scenario.category not in CATEGORIES:
        problems.append(f"invalid category: {scenario.category}")
    if not scenario.actors:
        problems.append("no actors")
    if not scenario.steps:
        problems.append("no steps")
    for step in scenario.steps:
        if step.action not in ALLOWED_ACTIONS:
            problems.append(f"disallowed action: {step.action}")
        if _has_destructive(f"{step.action} {step.object_ref or ''}"):
            problems.append(f"destructive step: {step.action}")
    for status in scenario.allowed_statuses:
        if status not in ALLOWED_STATUSES:
            problems.append(f"unexpected status code: {status}")
    if scenario.decision_on_failure not in ("block", "require_approval", "warn"):
        problems.append(f"invalid decision_on_failure: {scenario.decision_on_failure}")
    return problems


def load_scenario(path: Path) -> Scenario:
    raw = cast("dict[str, object]", yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    return parse_scenario(raw)


def explain_scenario(scenario: Scenario) -> str:
    lines = [
        f"# Scenario {scenario.id} ({scenario.category})",
        "",
        f"Target route category: {scenario.target_route_category}",
        f"Actors: {', '.join(scenario.actors)}",
        "",
        "## Steps",
    ]
    for i, step in enumerate(scenario.steps, 1):
        ref = f" -> {step.object_ref}" if step.object_ref else ""
        lines.append(f"{i}. as {step.actor}: {step.action}"
                     f"{f' ({step.object_category})' if step.object_category else ''}{ref}")
    lines += [
        "",
        f"Expected secure behavior: {scenario.expected_status} "
        f"(allowed: {', '.join(str(s) for s in scenario.allowed_statuses) or 'n/a'})",
        f"Unsafe if: {scenario.unsafe_if_status}",
        f"Decision on failure: {scenario.decision_on_failure}",
        "",
        "_Non-destructive, local-twin-only validation. No real targets, no harmful payloads._",
        "",
    ]
    return "\n".join(lines)
