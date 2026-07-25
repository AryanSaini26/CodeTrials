"""v4.8 conformance, adversarial, performance, recovery, and privacy tools."""

from codetrials.attestation.conformance.golden import verify_golden_vector
from codetrials.attestation.conformance.performance import (
    PerformanceReport,
    measure_attestation_operations,
)
from codetrials.attestation.conformance.privacy import (
    PrivacyAudit,
    audit_attestation_privacy,
)
from codetrials.attestation.conformance.suite import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    RECOVERY_SCENARIOS,
    ScenarioResult,
    run_adversarial_suite,
    run_conformance_suite,
    run_recovery_suite,
)

__all__ = [
    "ADVERSARIAL_SCENARIOS",
    "CONFORMANCE_SCENARIOS",
    "RECOVERY_SCENARIOS",
    "PerformanceReport",
    "PrivacyAudit",
    "ScenarioResult",
    "audit_attestation_privacy",
    "measure_attestation_operations",
    "run_adversarial_suite",
    "run_conformance_suite",
    "run_recovery_suite",
    "verify_golden_vector",
]
