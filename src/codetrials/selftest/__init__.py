"""Self-test health checks for a CodeTrials installation."""

from codetrials.selftest.checks import CheckResult
from codetrials.selftest.doctor import DoctorReport, run_doctor
from codetrials.selftest.runner import SelfTestReport, run_self_test

__all__ = [
    "CheckResult",
    "DoctorReport",
    "SelfTestReport",
    "run_doctor",
    "run_self_test",
]
