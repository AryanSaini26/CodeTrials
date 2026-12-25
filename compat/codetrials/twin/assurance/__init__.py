"""Regression, CI, conformance, adversarial, performance, and recovery assurance."""

from codetrials.twin.assurance.ci import (
    TwinGitHubCheck,
    build_github_check,
)
from codetrials.twin.assurance.golden import (
    golden_vector,
    verify_golden_vector,
)
from codetrials.twin.assurance.performance import (
    PERFORMANCE_OPERATIONS,
    PerformanceReport,
    measure_twin_operations,
)
from codetrials.twin.assurance.privacy import PrivacyAudit, audit_twin_artifacts
from codetrials.twin.assurance.recovery import (
    RECOVERY_SCENARIOS,
    run_recovery_suite,
)
from codetrials.twin.assurance.regression import (
    RegressionBindings,
    RegressionCheck,
    check_verification_regression,
)
from codetrials.twin.assurance.suites import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    run_adversarial_suite,
    run_conformance_suite,
)

__all__ = [
    "ADVERSARIAL_SCENARIOS",
    "CONFORMANCE_SCENARIOS",
    "PERFORMANCE_OPERATIONS",
    "RECOVERY_SCENARIOS",
    "PerformanceReport",
    "PrivacyAudit",
    "RegressionBindings",
    "RegressionCheck",
    "TwinGitHubCheck",
    "audit_twin_artifacts",
    "build_github_check",
    "check_verification_regression",
    "golden_vector",
    "measure_twin_operations",
    "run_adversarial_suite",
    "run_conformance_suite",
    "run_recovery_suite",
    "verify_golden_vector",
]
