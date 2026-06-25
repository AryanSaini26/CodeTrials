"""Runtime blast-radius budget tracking."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.db import RunRepository
from codetrials.runtime.actions import RuntimeAction


@dataclass(frozen=True, slots=True)
class BlastRadiusBudget:
    max_files_changed: int = 5
    max_lines_added: int = 250
    max_lines_removed: int = 250
    max_test_files_modified: int = 2
    max_dependency_files_modified: int = 0
    max_ci_files_modified: int = 0
    max_network_requests: int = 0
    max_commands: int = 50
    session_timeout_minutes: int = 60


@dataclass(frozen=True, slots=True)
class BudgetUsage:
    files_changed: int
    test_files_modified: int
    dependency_files_modified: int
    ci_files_modified: int
    network_requests: int
    commands: int


@dataclass(frozen=True, slots=True)
class BudgetStatus:
    budget: BlastRadiusBudget
    usage: BudgetUsage
    exceeded: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.exceeded


_FILE_ACTIONS = {
    "write_file",
    "delete_file",
    "move_file",
    "modify_test",
    "modify_ci",
    "modify_dependency",
}
_COMMAND_ACTIONS = {
    "run_command",
    "git_status",
    "git_diff",
    "git_commit",
    "git_push",
    "install_dependency",
    "network_request",
}


def budget_from_intent(max_scope: dict[str, int] | None = None) -> BlastRadiusBudget:
    if not max_scope:
        return BlastRadiusBudget()
    defaults = BlastRadiusBudget()
    return BlastRadiusBudget(
        max_files_changed=int(max_scope.get("max_files_changed") or defaults.max_files_changed),
        max_lines_added=int(max_scope.get("max_lines_added") or defaults.max_lines_added),
        max_lines_removed=int(max_scope.get("max_lines_removed") or defaults.max_lines_removed),
        max_test_files_modified=int(
            max_scope.get("max_test_files_modified") or defaults.max_test_files_modified
        ),
        max_dependency_files_modified=int(
            max_scope.get("max_dependency_files_modified")
            or defaults.max_dependency_files_modified
        ),
        max_ci_files_modified=int(
            max_scope.get("max_ci_files_modified") or defaults.max_ci_files_modified
        ),
        max_network_requests=int(
            max_scope.get("max_network_requests") or defaults.max_network_requests
        ),
        max_commands=int(max_scope.get("max_commands") or defaults.max_commands),
        session_timeout_minutes=int(
            max_scope.get("session_timeout_minutes") or defaults.session_timeout_minutes
        ),
    )


def evaluate_budget(
    history: RunRepository,
    session_id: str,
    *,
    candidate: RuntimeAction | None = None,
    budget: BlastRadiusBudget | None = None,
) -> BudgetStatus:
    selected_budget = budget or BlastRadiusBudget()
    actions = [entry.action for entry in history.list_runtime_actions(session_id)]
    if candidate is not None:
        from codetrials.db.models import RuntimeActionRecord

        actions.append(
            RuntimeActionRecord(
                id=candidate.action_id,
                session_id=session_id,
                sequence_number=0,
                action_type=candidate.action_type,
                proposed_payload_json=candidate.proposed_json(),
                normalized_payload_json=candidate.normalized_json(),
                risk_score=0,
                status="candidate",
                created_at=candidate.timestamp,
            )
        )
    usage = BudgetUsage(
        files_changed=sum(1 for action in actions if action.action_type in _FILE_ACTIONS),
        test_files_modified=sum(1 for action in actions if action.action_type == "modify_test"),
        dependency_files_modified=sum(
            1
            for action in actions
            if action.action_type in {"modify_dependency", "install_dependency"}
        ),
        ci_files_modified=sum(1 for action in actions if action.action_type == "modify_ci"),
        network_requests=sum(1 for action in actions if action.action_type == "network_request"),
        commands=sum(1 for action in actions if action.action_type in _COMMAND_ACTIONS),
    )
    exceeded: list[str] = []
    _check(exceeded, "max_files_changed", usage.files_changed, selected_budget.max_files_changed)
    _check(
        exceeded,
        "max_test_files_modified",
        usage.test_files_modified,
        selected_budget.max_test_files_modified,
    )
    _check(
        exceeded,
        "max_dependency_files_modified",
        usage.dependency_files_modified,
        selected_budget.max_dependency_files_modified,
    )
    _check(
        exceeded,
        "max_ci_files_modified",
        usage.ci_files_modified,
        selected_budget.max_ci_files_modified,
    )
    _check(
        exceeded,
        "max_network_requests",
        usage.network_requests,
        selected_budget.max_network_requests,
    )
    _check(exceeded, "max_commands", usage.commands, selected_budget.max_commands)
    return BudgetStatus(budget=selected_budget, usage=usage, exceeded=tuple(exceeded))


def _check(exceeded: list[str], name: str, value: int, limit: int) -> None:
    if value > limit:
        exceeded.append(name)
