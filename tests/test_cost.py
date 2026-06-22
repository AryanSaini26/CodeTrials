from pathlib import Path

from codetrials.orchestrator import estimate_cost
from codetrials.planner import PlannedRun
from codetrials.schemas import AgentConfig, CostConfig, TaskConfig
from codetrials.schemas.suite import RiskPolicyConfig


def _plan(cost: CostConfig | None) -> PlannedRun:
    return PlannedRun(
        agent=AgentConfig(
            name="agent",
            command_template=["agent", "{task_file}"],
            cost=cost,
        ),
        task=TaskConfig(id="task", title="Task", prompt="Fix"),
        repository_path=Path("."),
        base_ref="HEAD",
        timeout_seconds=60,
        setup=(),
        verify=(),
        risk_policy=RiskPolicyConfig(),
    )


def test_cost_combines_fixed_and_per_minute_rates() -> None:
    cost = CostConfig(fixed_per_run_usd=0.02, per_minute_usd=0.01)
    assert estimate_cost(_plan(cost), 30_000) == 0.025


def test_missing_cost_is_unavailable() -> None:
    assert estimate_cost(_plan(None), 30_000) is None
