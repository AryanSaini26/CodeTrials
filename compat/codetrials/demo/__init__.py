"""Self-contained product demos that run with no API keys."""

from codetrials.demo.runner import (
    DemoResult,
    demos_root,
    latest_report,
    reset_demos,
    run_scenario,
)
from codetrials.demo.scenarios import DemoScenario, get_scenario, scenario_names

__all__ = [
    "DemoResult",
    "DemoScenario",
    "demos_root",
    "get_scenario",
    "latest_report",
    "reset_demos",
    "run_scenario",
    "scenario_names",
]
