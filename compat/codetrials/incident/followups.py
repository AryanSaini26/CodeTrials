"""Incident follow-up task generation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.attribution import IncidentAttribution
from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery import IncidentRecoveryPlan
from codetrials.incident.recovery_verification import IncidentRecoveryVerification

FOLLOWUP_CATEGORIES: tuple[str, ...] = (
    "add_regression_pack",
    "add_validation_scenario",
    "tighten_release_policy",
    "add_monitor",
    "improve_rollback_plan",
    "fix_test_gap",
    "fix_observability_gap",
    "update_codeowners",
    "downgrade_agent_trust",
    "update_agent_routing",
    "add_intelligence_advisory",
    "update_runbook",
)


class IncidentFollowupsError(ValueError):
    """Raised when incident follow-ups cannot be generated or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentFollowupTask:
    task_id: str
    category: str
    title: str
    owner_route: str
    priority: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "task_id": self.task_id,
            "category": self.category,
            "title": self.title,
            "owner_route": self.owner_route,
            "priority": self.priority,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class IncidentFollowups:
    followups_id: str
    incident_id: str
    tasks: tuple[IncidentFollowupTask, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "followups_id": self.followups_id,
            "incident_id": self.incident_id,
            "tasks": [task.to_dict() for task in self.tasks],
            "limitations": list(self.limitations),
        }


def generate_followups(
    signal: IncidentSignal,
    *,
    classification: IncidentFailureClassification | None = None,
    recovery_plan: IncidentRecoveryPlan | None = None,
    recovery_verification: IncidentRecoveryVerification | None = None,
    attribution: IncidentAttribution | None = None,
) -> IncidentFollowups:
    categories = set(classification.categories if classification is not None else ())
    owner_route = _owner_route(signal)
    specs: list[tuple[str, str, str, tuple[str, ...]]] = []
    if "validation_gap" in categories or "test_gap" in categories:
        specs.append(
            (
                "add_validation_scenario",
                "Add validation coverage for the incident failure bucket",
                "high",
                ("VALIDATION_GAP_CONTRIBUTED",),
            )
        )
        specs.append(
            (
                "add_regression_pack",
                "Add a regression pack for this incident category",
                "high",
                ("VALIDATION_GAP_CONTRIBUTED",),
            )
        )
        specs.append(("fix_test_gap", "Close the related test gap", "medium", ("TEST_GAP",)))
    if "missing_monitor" in categories or "observability_gap" in categories:
        specs.append(
            (
                "add_monitor",
                "Add monitor coverage for the incident signal bucket",
                "high",
                ("MISSING_MONITOR_CONTRIBUTED",),
            )
        )
        specs.append(
            (
                "fix_observability_gap",
                "Close the observability gap for this service category",
                "medium",
                ("MISSING_MONITOR_CONTRIBUTED",),
            )
        )
    if "bad_rollback_plan" in categories or _manual_recovery(recovery_plan):
        specs.append(
            (
                "improve_rollback_plan",
                "Improve the rollback plan for this release category",
                "high",
                ("ROLLBACK_DELAY_DETECTED",),
            )
        )
    if recovery_verification is not None and recovery_verification.blocking:
        specs.append(
            (
                "tighten_release_policy",
                "Block future releases until recovery verification passes",
                "critical",
                tuple(recovery_verification.blocking_reasons),
            )
        )
    if attribution is not None and attribution.classification in {"likely", "confirmed_by_fixture"}:
        specs.append(
            (
                "downgrade_agent_trust",
                "Review agent trust for this failure bucket",
                "medium",
                ("AGENT_TRUST_DOWNGRADE_RECOMMENDED",),
            )
        )
        specs.append(
            (
                "update_agent_routing",
                "Route similar agent changes through stricter review",
                "medium",
                ("AGENT_TRUST_DOWNGRADE_RECOMMENDED",),
            )
        )
    specs.append(
        (
            "update_runbook",
            "Update the incident runbook with the recovery and verification path",
            "medium",
            ("INCIDENT_FOLLOWUP_REQUIRED",),
        )
    )
    specs.append(
        (
            "add_intelligence_advisory",
            "Publish aggregate-only learning for this incident bucket",
            "low",
            ("INCIDENT_INTELLIGENCE_LEARNING",),
        )
    )
    tasks = tuple(
        _task(signal.incident_id, owner_route, category, title, priority, reason_codes)
        for category, title, priority, reason_codes in _dedupe_specs(specs)
    )
    return IncidentFollowups(
        followups_id=f"ctfollow_{_hash_text(signal.incident_id + ':' + str(len(tasks)))[:16]}",
        incident_id=signal.incident_id,
        tasks=tasks,
        limitations=(
            "Follow-ups are generated from public-safe incident categories only.",
            "Owners are routed by service category, not by private usernames or team names.",
        ),
    )


def followups_to_json(followups: IncidentFollowups) -> str:
    return json.dumps(followups.to_dict(), indent=2, sort_keys=True) + "\n"


def load_followups_file(path: Path) -> IncidentFollowups:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentFollowupsError(f"followups not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentFollowupsError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    tasks_raw = payload.get("tasks", [])
    tasks: list[IncidentFollowupTask] = []
    if isinstance(tasks_raw, list):
        for item in cast(list[object], tasks_raw):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                tasks.append(
                    IncidentFollowupTask(
                        task_id=str(record.get("task_id", "")),
                        category=str(record.get("category", "")),
                        title=str(record.get("title", "")),
                        owner_route=str(record.get("owner_route", "unknown")),
                        priority=str(record.get("priority", "medium")),
                        reason_codes=tuple(_strings(record, "reason_codes")),
                    )
                )
    return IncidentFollowups(
        followups_id=str(payload.get("followups_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        tasks=tuple(tasks),
        limitations=tuple(_strings(payload, "limitations")),
    )


def render_followups_markdown(followups: IncidentFollowups) -> str:
    lines = [
        "# Incident follow-up tasks",
        "",
        f"Incident: `{followups.incident_id}`",
        "",
    ]
    for task in followups.tasks:
        lines.extend(
            [
                f"## {task.title}",
                f"- Category: `{task.category}`",
                f"- Owner route: `{task.owner_route}`",
                f"- Priority: `{task.priority}`",
                f"- Reason codes: `{', '.join(task.reason_codes) or 'none'}`",
                "",
            ]
        )
    if not followups.tasks:
        lines.append("No follow-up tasks were generated.")
    return "\n".join(lines)


def _task(
    incident_id: str,
    owner_route: str,
    category: str,
    title: str,
    priority: str,
    reason_codes: tuple[str, ...],
) -> IncidentFollowupTask:
    seed = f"{incident_id}:{category}:{title}"
    return IncidentFollowupTask(
        task_id=f"cttask_{_hash_text(seed)[:16]}",
        category=category,
        title=title,
        owner_route=owner_route,
        priority=priority,
        reason_codes=reason_codes,
    )


def _dedupe_specs(
    specs: list[tuple[str, str, str, tuple[str, ...]]],
) -> list[tuple[str, str, str, tuple[str, ...]]]:
    seen: set[str] = set()
    deduped: list[tuple[str, str, str, tuple[str, ...]]] = []
    for category, title, priority, reason_codes in specs:
        if category not in FOLLOWUP_CATEGORIES or category in seen:
            continue
        seen.add(category)
        deduped.append((category, title, priority, reason_codes))
    return deduped


def _owner_route(signal: IncidentSignal) -> str:
    return next(iter(signal.affected_service_categories), "unknown")


def _manual_recovery(plan: IncidentRecoveryPlan | None) -> bool:
    return plan is not None and plan.recommended_option == "manual_escalation"


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _hash_text(value: str) -> str:
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()
