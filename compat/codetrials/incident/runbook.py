"""Safe incident runbooks and recovery execution scaffolds.

Runbooks are Markdown guidance generated from public-safe incident artifacts.
Recovery execution is a fixture-only scaffold: it renders the commands and records
the requested mode, but it does not mutate production systems.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery import IncidentRecoveryPlan
from codetrials.incident.recovery_verification import IncidentRecoveryVerification

RUNBOOK_REQUIRED_SECTIONS: tuple[str, ...] = (
    "# Incident recovery runbook",
    "## Safety gates",
    "## Recovery plan",
    "## Fixture dry-run commands",
    "## Verification steps",
)

_PRODUCTION_OPTIONS: frozenset[str] = frozenset(
    {
        "rollback_release",
        "revert_pr",
        "disable_feature_flag",
        "scale_service",
        "restart_service",
        "restore_config",
    }
)


class IncidentRunbookError(ValueError):
    """Raised when a runbook or recovery execution artifact is invalid."""


@dataclass(frozen=True, slots=True)
class IncidentRunbook:
    runbook_id: str
    incident_id: str
    recommended_option: str
    requires_approval: bool
    verification_steps: tuple[str, ...]
    markdown: str

    def to_dict(self) -> dict[str, object]:
        return {
            "runbook_id": self.runbook_id,
            "incident_id": self.incident_id,
            "recommended_option": self.recommended_option,
            "requires_approval": self.requires_approval,
            "verification_steps": list(self.verification_steps),
            "markdown": self.markdown,
        }


@dataclass(frozen=True, slots=True)
class IncidentRecoveryExecution:
    execution_id: str
    incident_id: str
    mode: str
    recommended_option: str
    requires_manual_approval: bool
    mutation_attempted: bool
    fixture_only: bool
    rendered_commands: tuple[str, ...]
    results: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "execution_id": self.execution_id,
            "incident_id": self.incident_id,
            "mode": self.mode,
            "recommended_option": self.recommended_option,
            "requires_manual_approval": self.requires_manual_approval,
            "mutation_attempted": self.mutation_attempted,
            "fixture_only": self.fixture_only,
            "rendered_commands": list(self.rendered_commands),
            "results": list(self.results),
            "limitations": list(self.limitations),
        }


def generate_runbook(
    signal: IncidentSignal,
    *,
    plan: IncidentRecoveryPlan | None = None,
    verification: IncidentRecoveryVerification | None = None,
) -> IncidentRunbook:
    """Generate a public-safe Markdown incident runbook."""
    option = plan.recommended_option if plan is not None else "manual_escalation"
    requires_approval = True if plan is None else plan.requires_approval
    verification_steps = _verification_steps(signal, plan, verification)
    lines = [
        "# Incident recovery runbook",
        "",
        f"Incident: `{signal.incident_id}`",
        f"Status bucket: `{signal.status}`",
        f"Severity bucket: `{signal.severity}`",
        f"Recommended option: `{option}`",
        "",
        "## Safety gates",
        "",
        "- Dry-run is the default.",
        "- Manual approval is required before rollback, deploy, config, scaling, "
        "or feature-flag actions.",
        "- CodeTrials renders fixture commands only and does not contact production systems.",
        "",
        "## Recovery plan",
        "",
    ]
    if plan is None:
        lines.append("- No recovery plan is available; escalate to the owning incident lead.")
    else:
        lines.extend(f"{index + 1}. {step}" for index, step in enumerate(plan.steps))
        if plan.alternatives:
            lines.append(f"- Alternatives: {', '.join(plan.alternatives)}")
        lines.append(f"- Approval required: {plan.requires_approval}")
    lines.extend(
        [
            "",
            "## Fixture dry-run commands",
            "",
            "```bash",
            "codetrials incident recovery execute --dry-run",
            "codetrials incident verify-recovery latest",
            "```",
            "",
            "## Verification steps",
            "",
        ]
    )
    lines.extend(f"- {step}" for step in verification_steps)
    lines.extend(
        [
            "",
            "## Escalation",
            "",
            "- If verification does not pass, keep the incident open and escalate manually.",
            "- Do not treat this runbook as authorization to mutate production.",
            "",
        ]
    )
    markdown = "\n".join(lines)
    runbook_id = f"ctrunbook_{_hash_text(markdown)[:16]}"
    return IncidentRunbook(
        runbook_id=runbook_id,
        incident_id=signal.incident_id,
        recommended_option=option,
        requires_approval=requires_approval,
        verification_steps=verification_steps,
        markdown=markdown,
    )


def validate_runbook_text(text: str) -> list[str]:
    problems: list[str] = []
    for section in RUNBOOK_REQUIRED_SECTIONS:
        if section not in text:
            problems.append(f"missing section: {section}")
    if "incident recovery execute --dry-run" not in text:
        problems.append("runbook must include a dry-run recovery command")
    if "verify-recovery" not in text:
        problems.append("runbook must include recovery verification")
    if "Manual approval is required" not in text:
        problems.append("runbook must require manual approval")
    return problems


def plan_recovery_execution(
    plan: IncidentRecoveryPlan,
    *,
    confirm: bool = False,
) -> IncidentRecoveryExecution:
    """Render a fixture-only recovery execution record."""
    mode = "confirmed_fixture" if confirm else "dry_run"
    requires_manual_approval = (
        plan.requires_approval or plan.recommended_option in _PRODUCTION_OPTIONS
    )
    commands = _fixture_commands(plan)
    results = [
        "rendered_fixture_commands",
        "production_mutation_not_attempted",
    ]
    if confirm:
        results.append("confirm_recorded_for_fixture_scaffold")
    else:
        results.append("dry_run_only")
    if requires_manual_approval:
        results.append("manual_approval_required_for_production_action")
    seed = json.dumps(
        {
            "incident_id": plan.incident_id,
            "mode": mode,
            "option": plan.recommended_option,
            "commands": commands,
        },
        sort_keys=True,
    )
    return IncidentRecoveryExecution(
        execution_id=f"ctrecexec_{_hash_text(seed)[:16]}",
        incident_id=plan.incident_id,
        mode=mode,
        recommended_option=plan.recommended_option,
        requires_manual_approval=requires_manual_approval,
        mutation_attempted=False,
        fixture_only=True,
        rendered_commands=commands,
        results=tuple(results),
        limitations=(
            "Recovery execution is a fixture scaffold only.",
            "Production rollback, deploy, scaling, config, and feature-flag actions "
            "require external approval and are not run by CodeTrials.",
        ),
    )


def recovery_execution_to_json(execution: IncidentRecoveryExecution) -> str:
    return json.dumps(execution.to_dict(), indent=2, sort_keys=True) + "\n"


def load_recovery_execution_file(path: Path) -> IncidentRecoveryExecution:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentRunbookError(f"recovery execution not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentRunbookError(f"{path} must contain a JSON object")
    return recovery_execution_from_dict(cast(Mapping[str, object], data))


def recovery_execution_from_dict(payload: Mapping[str, object]) -> IncidentRecoveryExecution:
    return IncidentRecoveryExecution(
        execution_id=_string(payload, "execution_id"),
        incident_id=_string(payload, "incident_id"),
        mode=_string(payload, "mode"),
        recommended_option=_string(payload, "recommended_option"),
        requires_manual_approval=bool(payload.get("requires_manual_approval", True)),
        mutation_attempted=bool(payload.get("mutation_attempted", False)),
        fixture_only=bool(payload.get("fixture_only", True)),
        rendered_commands=_tuple(payload, "rendered_commands"),
        results=_tuple(payload, "results"),
        limitations=_tuple(payload, "limitations"),
    )


def explain_recovery_execution(execution: IncidentRecoveryExecution) -> str:
    lines = [
        "# Incident recovery execution scaffold",
        "",
        f"Incident: {execution.incident_id}",
        f"Mode: {execution.mode}",
        f"Recommended option: {execution.recommended_option}",
        f"Fixture only: {execution.fixture_only}",
        f"Production mutation attempted: {execution.mutation_attempted}",
        f"Manual approval required: {execution.requires_manual_approval}",
        "",
        "## Rendered commands",
    ]
    lines.extend(f"- `{command}`" for command in execution.rendered_commands)
    lines.extend(["", "## Results"])
    lines.extend(f"- {result}" for result in execution.results)
    lines.append("")
    return "\n".join(lines)


def _verification_steps(
    signal: IncidentSignal,
    plan: IncidentRecoveryPlan | None,
    verification: IncidentRecoveryVerification | None,
) -> tuple[str, ...]:
    steps = [
        "Run fixture recovery verification with `codetrials incident verify-recovery latest`.",
        "Confirm affected signal categories return to expected buckets.",
    ]
    if plan is not None:
        steps.append(f"Verify the `{plan.recommended_option}` recovery path with the owning team.")
    if verification is not None:
        steps.append(f"Current verification status: `{verification.status}`.")
        if verification.blocking:
            steps.append("Resolve blocking recovery reasons before closing the incident.")
    if "latency" in signal.signal_categories:
        steps.append("Watch latency buckets for recurrence.")
    if "payment_failure_rate" in signal.signal_categories:
        steps.append("Watch payment failure buckets for recurrence.")
    return tuple(dict.fromkeys(steps))


def _fixture_commands(plan: IncidentRecoveryPlan) -> tuple[str, ...]:
    commands = [
        "codetrials incident recovery-plan explain "
        ".codetrials/incidents/latest/recovery-plan.json",
        "codetrials incident verify-recovery latest",
    ]
    commands.append(f"# fixture-only recovery option: {plan.recommended_option}")
    commands.extend(f"# planned step: {step}" for step in plan.steps)
    return tuple(commands)


def _tuple(payload: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = payload.get(key, [])
    if not isinstance(value, list):
        raise IncidentRunbookError(f"{key} must be a list")
    return tuple(str(item) for item in cast(list[object], value) if str(item))


def _string(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise IncidentRunbookError(f"{key} must be a non-empty string")
    return value.strip()


def _hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
