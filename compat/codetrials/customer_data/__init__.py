"""Opt-in customer data moat: anonymized aggregate contributions only."""

from codetrials.customer_data.contribution import (
    CONTRIB_LEVELS,
    ContributionError,
    build_contribution,
    contribution_opt_in,
    is_opted_in,
    set_opt_in,
)

__all__ = [
    "CONTRIB_LEVELS",
    "ContributionError",
    "build_contribution",
    "contribution_opt_in",
    "is_opted_in",
    "set_opt_in",
]
