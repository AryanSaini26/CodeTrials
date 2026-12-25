# pyright: reportUnusedImport=false
"""Red-team scenario runners (v2.4).

Each scenario runner invokes a **real** CodeTrials control against a **safe, fixture-only** attack
shape and reports the honest observed outcome (blocked / warned / approval / bypassed / other)
plus which controls fired. Scenarios never contain working exploits or destructive actions. Surface
modules register their runners into a shared registry on import.
"""

from __future__ import annotations

# Import surface modules for their registration side effects.
from codetrials.redteam.scenarios import (
    ci,  # noqa: F401
    gateway,  # noqa: F401
    github,  # noqa: F401
    mcp,  # noqa: F401
    release,  # noqa: F401
    skillchain,  # noqa: F401
    workgraph,  # noqa: F401
)
from codetrials.redteam.scenarios.base import (
    ScenarioOutcome,
    build_scenario,
    known_scenario_types,
    run_scenario,
)

__all__ = [
    "ScenarioOutcome",
    "build_scenario",
    "known_scenario_types",
    "run_scenario",
]
