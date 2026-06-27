"""CodeTrials Intelligence Network: privacy-safe, opt-in agent reliability intelligence.

This package turns anonymized aggregate buckets — never source code, diffs, prompts,
paths, or identities — into failure fingerprints, signed advisories, and updated
policy/probe/attack packs that make every CodeTrials deployment safer over time.
"""

from codetrials.intelligence.contribution import (
    Contribution,
    ContributionBundle,
    ContributionError,
    build_contributions,
    contribution_status,
    is_opted_in,
    preview_path,
    set_consent,
    write_preview,
)
from codetrials.intelligence.schema import (
    SCHEMA_VERSION,
    ContributionSchemaError,
    VerificationSummary,
    assert_valid,
    validate_contribution,
)

__all__ = [
    "SCHEMA_VERSION",
    "Contribution",
    "ContributionBundle",
    "ContributionError",
    "ContributionSchemaError",
    "VerificationSummary",
    "assert_valid",
    "build_contributions",
    "contribution_status",
    "is_opted_in",
    "preview_path",
    "set_consent",
    "validate_contribution",
    "write_preview",
]
