"""Agent TrustOps + Enterprise Security Review Exchange primitives (v4.5).

This package is intentionally local-first and source-free. It turns existing CodeTrials evidence
into review-answer support states without storing raw questionnaires, source code, logs, prompts,
destinations, customer names, or credentials in public artifacts.
"""

from codetrials.trustops.gate import (
    CorpusEvidence,
    FeatureMapping,
    TrustOpsGateResult,
    evaluate_corpus,
    evaluate_feature_mapping,
)
from codetrials.trustops.privacy import (
    TrustOpsPrivacyCheck,
    assert_trustops_public_artifact,
    check_public_artifact_tree,
)
from codetrials.trustops.questions import IntakeResult, SourceQuestion, parse_questions
from codetrials.trustops.requirements import (
    RequirementRegistry,
    TrustOpsRequirement,
    default_registry,
)
from codetrials.trustops.storage import (
    TRUSTOPS_DIRECTORIES,
    TrustOpsStatus,
    TrustOpsWorkspace,
)

__all__ = [
    "TRUSTOPS_DIRECTORIES",
    "CorpusEvidence",
    "FeatureMapping",
    "IntakeResult",
    "RequirementRegistry",
    "SourceQuestion",
    "TrustOpsGateResult",
    "TrustOpsPrivacyCheck",
    "TrustOpsRequirement",
    "TrustOpsStatus",
    "TrustOpsWorkspace",
    "assert_trustops_public_artifact",
    "check_public_artifact_tree",
    "default_registry",
    "evaluate_corpus",
    "evaluate_feature_mapping",
    "parse_questions",
]
