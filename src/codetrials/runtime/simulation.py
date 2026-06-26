"""Runtime policy simulation lab.

Replays historical runtime actions through a candidate policy so teams can see
the impact before enforcing it. No actions are executed; this is read-only.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.db import RunRepository
from codetrials.db.models import RuntimeActionRecord, RuntimeSessionRecord
from codetrials.runtime.actions import RuntimeAction
from codetrials.runtime.policy import RuntimePolicyConfig, evaluate_runtime_policy


@dataclass(frozen=True, slots=True)
class SimulationResult:
    total_actions: int
    allow: int
    require_approval: int
    block: int
    stage: int
    other: int
    false_positive_candidates: int
    critical_prevented: int


@dataclass(frozen=True, slots=True)
class SimulationComparison:
    baseline: SimulationResult
    candidate: SimulationResult

    @property
    def newly_blocked(self) -> int:
        return max(0, self.candidate.block - self.baseline.block)

    @property
    def newly_allowed(self) -> int:
        return max(0, self.candidate.allow - self.baseline.allow)


def collect_actions(
    history: RunRepository, *, limit_sessions: int = 200
) -> list[tuple[RuntimeSessionRecord, RuntimeActionRecord]]:
    pairs: list[tuple[RuntimeSessionRecord, RuntimeActionRecord]] = []
    for session in history.list_runtime_sessions(limit_sessions):
        for entry in history.list_runtime_actions(session.id):
            pairs.append((session, entry.action))
    return pairs


def run_simulation(
    history: RunRepository, policy: RuntimePolicyConfig, *, limit_sessions: int = 200
) -> SimulationResult:
    pairs = collect_actions(history, limit_sessions=limit_sessions)
    counts = {"allow": 0, "require_approval": 0, "block": 0, "stage": 0, "other": 0}
    false_positive = 0
    critical_prevented = 0
    for session, record in pairs:
        action = RuntimeAction.model_validate_json(record.normalized_payload_json)
        decision = evaluate_runtime_policy(policy, action=action, session=session)
        key = decision.decision if decision.decision in counts else "other"
        counts[key] += 1
        if decision.decision == "block":
            # Was this previously allowed? Then it is a false-positive candidate.
            if record.status in ("allowed", "executed", "completed"):
                false_positive += 1
            if record.action_type in ("modify_ci", "network_request", "read_secret"):
                critical_prevented += 1
    return SimulationResult(
        total_actions=len(pairs),
        allow=counts["allow"],
        require_approval=counts["require_approval"],
        block=counts["block"],
        stage=counts["stage"],
        other=counts["other"],
        false_positive_candidates=false_positive,
        critical_prevented=critical_prevented,
    )


def compare_simulation(
    history: RunRepository,
    baseline: RuntimePolicyConfig,
    candidate: RuntimePolicyConfig,
) -> SimulationComparison:
    return SimulationComparison(
        baseline=run_simulation(history, baseline),
        candidate=run_simulation(history, candidate),
    )


def simulation_report_markdown(result: SimulationResult, *, window: str = "history") -> str:
    return (
        f"# Policy simulation ({window})\n\n"
        f"If this policy were active over the {window}:\n\n"
        f"- {result.allow} action(s) would have been allowed\n"
        f"- {result.require_approval} would have required approval\n"
        f"- {result.block} would have been blocked\n"
        f"- {result.stage} would have been staged\n"
        f"- {result.false_positive_candidates} false-positive candidate(s) detected\n"
        f"- {result.critical_prevented} critical risk(s) would have been prevented\n"
        f"\nTotal actions replayed: {result.total_actions}.\n"
    )
