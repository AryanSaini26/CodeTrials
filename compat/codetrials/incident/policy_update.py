"""Incident policy update planning.

The v1.7 policy update planner produces concrete recurrence-prevention patches
as public-safe text. Applying a plan is confirm-gated and writes only managed
incident artifacts; it does not mutate production policy systems.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.followups import IncidentFollowups
from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery_verification import IncidentRecoveryVerification

POLICY_UPDATE_TARGETS: tuple[str, ...] = (
    "pr_firewall_policy",
    "release_assurance_policy",
    "validation_campaign_policy",
    "monitor_pack_policy",
    "agent_routing_policy",
    "context_firewall_policy",
    "kernel_policy",
    "remediation_verification_policy",
    "codeowners_routing_policy",
)


class IncidentPolicyUpdateError(ValueError):
    """Raised when a policy update plan cannot be generated, loaded, or applied."""


@dataclass(frozen=True, slots=True)
class IncidentPolicyUpdate:
    update_id: str
    target: str
    action: str
    patch: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "update_id": self.update_id,
            "target": self.target,
            "action": self.action,
            "patch": self.patch,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class IncidentPolicyUpdatePlan:
    policy_update_plan_id: str
    incident_id: str
    updates: tuple[IncidentPolicyUpdate, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "policy_update_plan_id": self.policy_update_plan_id,
            "incident_id": self.incident_id,
            "updates": [update.to_dict() for update in self.updates],
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True, slots=True)
class PolicyUpdateApplyResult:
    dry_run: bool
    applied: bool
    patch_text: str
    artifact_path: str | None

    def to_dict(self) -> dict[str, object]:
        return {
            "dry_run": self.dry_run,
            "applied": self.applied,
            "patch_text": self.patch_text,
            "artifact_path": self.artifact_path,
        }


def build_policy_update_plan(
    signal: IncidentSignal,
    *,
    classification: IncidentFailureClassification | None = None,
    followups: IncidentFollowups | None = None,
    recovery_verification: IncidentRecoveryVerification | None = None,
) -> IncidentPolicyUpdatePlan:
    categories = set(classification.categories if classification is not None else ())
    followup_categories: set[str] = (
        {task.category for task in followups.tasks} if followups else set()
    )
    owner_route = next(iter(signal.affected_service_categories), "unknown")
    specs: list[tuple[str, str, str, tuple[str, ...]]] = []

    if "validation_gap" in categories or "add_validation_scenario" in followup_categories:
        specs.append(
            (
                "validation_campaign_policy",
                "require_incident_regression_scenario",
                _yaml_patch("validation", "required_failure_modes", categories or {"unknown"}),
                ("VALIDATION_GAP_CONTRIBUTED",),
            )
        )
    if "missing_monitor" in categories or "add_monitor" in followup_categories:
        specs.append(
            (
                "monitor_pack_policy",
                "require_incident_signal_monitor",
                _yaml_patch("monitors", "required_signal_categories", signal.signal_categories),
                ("MISSING_MONITOR_CONTRIBUTED",),
            )
        )
    if "tighten_release_policy" in followup_categories:
        specs.append(
            (
                "release_assurance_policy",
                "block_until_recovery_verification_passes",
                _yaml_patch("release_gate", "require_recovery_verification", {"true"}),
                ("POLICY_GAP_DETECTED",),
            )
        )
    if "downgrade_agent_trust" in followup_categories:
        specs.append(
            (
                "agent_routing_policy",
                "route_incident_bucket_to_manual_review",
                _yaml_patch("agent_routing", "manual_review_categories", categories),
                ("AGENT_TRUST_DOWNGRADE_RECOMMENDED",),
            )
        )
    if "update_codeowners" in followup_categories or owner_route != "unknown":
        specs.append(
            (
                "codeowners_routing_policy",
                "route_owner_category_for_incident_bucket",
                _yaml_patch("owner_routes", "required_owner_categories", {owner_route}),
                ("CODEOWNER_ROUTE_RECOMMENDED",),
            )
        )
    if recovery_verification is not None and recovery_verification.blocking:
        specs.append(
            (
                "remediation_verification_policy",
                "block_when_recovery_regression_still_fails",
                _yaml_patch(
                    "remediation",
                    "blocking_recovery_reasons",
                    recovery_verification.blocking_reasons,
                ),
                ("REGRESSION_STILL_FAILING",),
            )
        )
    if not specs:
        specs.append(
            (
                "release_assurance_policy",
                "record_incident_review_requirement",
                _yaml_patch("release_gate", "incident_review_required", {"true"}),
                ("INCIDENT_REVIEW_REQUIRED",),
            )
        )

    updates = tuple(
        IncidentPolicyUpdate(
            update_id=f"ctpolupd_{_hash_text(signal.incident_id + target + action)[:16]}",
            target=target,
            action=action,
            patch=patch,
            reason_codes=reason_codes,
        )
        for target, action, patch, reason_codes in _dedupe_specs(specs)
    )
    plan_seed = signal.incident_id + str(len(updates))
    return IncidentPolicyUpdatePlan(
        policy_update_plan_id=f"ctpolplan_{_hash_text(plan_seed)[:16]}",
        incident_id=signal.incident_id,
        updates=updates,
        limitations=(
            "Policy updates are proposed from public-safe incident buckets only.",
            "Apply is confirm-gated and writes managed incident artifacts, "
            "not live policy systems.",
        ),
    )


def validate_policy_update_plan(plan: IncidentPolicyUpdatePlan) -> list[str]:
    problems: list[str] = []
    if not plan.policy_update_plan_id.startswith("ctpolplan_"):
        problems.append("invalid policy_update_plan_id")
    if not plan.updates:
        problems.append("policy update plan has no updates")
    for update in plan.updates:
        if not update.update_id.startswith("ctpolupd_"):
            problems.append(f"{update.target}: invalid update_id")
        if update.target not in POLICY_UPDATE_TARGETS:
            problems.append(f"invalid policy update target: {update.target}")
        if not update.action:
            problems.append(f"{update.target}: missing action")
        if not update.patch:
            problems.append(f"{update.target}: missing patch")
    return problems


def apply_policy_update_plan(
    plan: IncidentPolicyUpdatePlan,
    *,
    confirm: bool,
    artifact_path: Path | None = None,
) -> PolicyUpdateApplyResult:
    problems = validate_policy_update_plan(plan)
    if problems:
        raise IncidentPolicyUpdateError("; ".join(problems))
    patch_text = render_policy_update_patch(plan)
    if not confirm:
        return PolicyUpdateApplyResult(
            dry_run=True,
            applied=False,
            patch_text=patch_text,
            artifact_path=None,
        )
    if artifact_path is None:
        raise IncidentPolicyUpdateError("artifact_path is required when confirm=True")
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text(patch_text, encoding="utf-8")
    return PolicyUpdateApplyResult(
        dry_run=False,
        applied=True,
        patch_text=patch_text,
        artifact_path=str(artifact_path),
    )


def render_policy_update_patch(plan: IncidentPolicyUpdatePlan) -> str:
    lines = [
        "# CodeTrials incident policy update patch",
        f"# Incident: {plan.incident_id}",
        "",
    ]
    for update in plan.updates:
        lines.extend(
            [
                f"## {update.target}",
                f"action: {update.action}",
                "patch:",
                update.patch.rstrip(),
                f"reason_codes: {', '.join(update.reason_codes) or 'none'}",
                "",
            ]
        )
    return "\n".join(lines)


def explain_policy_update_plan(plan: IncidentPolicyUpdatePlan) -> str:
    lines = [
        "# Incident policy update plan",
        "",
        f"Incident: {plan.incident_id}",
        f"Updates: {len(plan.updates)}",
        "",
    ]
    for update in plan.updates:
        lines.append(f"- `{update.target}`: {update.action}")
    return "\n".join(lines) + "\n"


def policy_update_plan_to_json(plan: IncidentPolicyUpdatePlan) -> str:
    return json.dumps(plan.to_dict(), indent=2, sort_keys=True) + "\n"


def load_policy_update_plan_file(path: Path) -> IncidentPolicyUpdatePlan:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentPolicyUpdateError(f"policy update plan not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentPolicyUpdateError(f"{path} must contain a JSON object")
    return policy_update_plan_from_dict(cast(Mapping[str, object], data))


def policy_update_plan_from_dict(payload: Mapping[str, object]) -> IncidentPolicyUpdatePlan:
    updates_raw = payload.get("updates", [])
    updates: list[IncidentPolicyUpdate] = []
    if isinstance(updates_raw, list):
        for item in cast(list[object], updates_raw):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                updates.append(
                    IncidentPolicyUpdate(
                        update_id=str(record.get("update_id", "")),
                        target=str(record.get("target", "")),
                        action=str(record.get("action", "")),
                        patch=str(record.get("patch", "")),
                        reason_codes=tuple(_strings(record, "reason_codes")),
                    )
                )
    return IncidentPolicyUpdatePlan(
        policy_update_plan_id=str(payload.get("policy_update_plan_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        updates=tuple(updates),
        limitations=tuple(_strings(payload, "limitations")),
    )


def _dedupe_specs(
    specs: list[tuple[str, str, str, tuple[str, ...]]],
) -> list[tuple[str, str, str, tuple[str, ...]]]:
    seen: set[tuple[str, str]] = set()
    deduped: list[tuple[str, str, str, tuple[str, ...]]] = []
    for target, action, patch, reason_codes in specs:
        key = (target, action)
        if key in seen:
            continue
        seen.add(key)
        deduped.append((target, action, patch, reason_codes))
    return deduped


def _yaml_patch(section: str, key: str, values: set[str] | tuple[str, ...]) -> str:
    normalized = sorted(str(value) for value in values if str(value))
    if not normalized:
        normalized = ["unknown"]
    value_lines = "\n".join(f"    - {value}" for value in normalized)
    return f"{section}:\n  {key}:\n{value_lines}\n"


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
