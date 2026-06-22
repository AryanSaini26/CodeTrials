from pathlib import Path

import pytest

from codetrials.config import load_suite
from codetrials.planner import PlanningError, build_plan

FIXTURE = Path(__file__).parent / "fixtures" / "valid-suite.yaml"


def test_builds_agent_task_matrix_with_inherited_checks() -> None:
    suite = load_suite(FIXTURE)

    plan = build_plan(suite, suite_path=FIXTURE)

    assert len(plan) == 1
    assert plan[0].agent.name == "fake"
    assert plan[0].task.id == "example"
    assert [step.name for step in plan[0].verify] == ["lint", "tests"]
    assert plan[0].timeout_seconds == 60


def test_rejects_unknown_selected_agent() -> None:
    suite = load_suite(FIXTURE)

    with pytest.raises(PlanningError, match="unknown agent"):
        build_plan(suite, suite_path=FIXTURE, selected_agents=("missing",))


def test_expands_attempts_and_cli_override() -> None:
    suite = load_suite(FIXTURE)
    suite.defaults.attempts = 2

    plan = build_plan(suite, suite_path=FIXTURE)
    overridden = build_plan(suite, suite_path=FIXTURE, attempts_override=3)

    assert [item.attempt for item in plan] == [1, 2]
    assert [item.attempt for item in overridden] == [1, 2, 3]
