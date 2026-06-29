"""Per-category validation logic.

Each validator decides, safely and locally, whether a scenario reproduces a vulnerable
behavior in the twin. Results are public-safe (status + reason code only); no harmful
payloads are generated or stored.
"""

from codetrials.validation.validators.dispatch import (
    ScenarioResult,
    evaluate_scenario,
)

__all__ = ["ScenarioResult", "evaluate_scenario"]
