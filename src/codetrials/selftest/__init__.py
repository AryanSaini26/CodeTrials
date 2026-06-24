"""Self-test health checks for a CodeTrials installation."""

from codetrials.selftest.checks import CheckResult
from codetrials.selftest.runner import SelfTestReport, run_self_test

__all__ = ["CheckResult", "SelfTestReport", "run_self_test"]
