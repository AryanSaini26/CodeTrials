"""CodeTrials Intelligence Network: privacy-safe, opt-in agent reliability intelligence.

This package turns anonymized aggregate buckets — never source code, diffs, prompts,
paths, or identities — into failure fingerprints, signed advisories, and updated
policy/probe/attack packs that make every CodeTrials deployment safer over time.
"""

from codetrials.intelligence.advisories import (
    Advisory,
    AdvisoryError,
    build_advisories,
    get_advisory,
    load_advisories,
    save_advisories,
    seed_advisories,
    sign_advisory,
    verify_advisory,
)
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
from codetrials.intelligence.fingerprints import (
    FailureFingerprint,
    build_fingerprints,
    load_fingerprints,
    save_fingerprints,
)
from codetrials.intelligence.ingestion import (
    IngestionError,
    IntelligenceStore,
    Receipt,
    current_schema,
    org_hash,
    verify_receipt,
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
    "Advisory",
    "AdvisoryError",
    "Contribution",
    "ContributionBundle",
    "ContributionError",
    "ContributionSchemaError",
    "FailureFingerprint",
    "IngestionError",
    "IntelligenceStore",
    "Receipt",
    "VerificationSummary",
    "assert_valid",
    "build_advisories",
    "build_contributions",
    "build_fingerprints",
    "contribution_status",
    "current_schema",
    "get_advisory",
    "is_opted_in",
    "load_advisories",
    "load_fingerprints",
    "org_hash",
    "preview_path",
    "save_advisories",
    "save_fingerprints",
    "seed_advisories",
    "set_consent",
    "sign_advisory",
    "validate_contribution",
    "verify_advisory",
    "verify_receipt",
    "write_preview",
]
