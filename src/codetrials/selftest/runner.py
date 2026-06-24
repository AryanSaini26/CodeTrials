"""Aggregate health checks into a self-test report."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials import __version__
from codetrials.selftest.checks import ALL_CHECKS, CheckResult


@dataclass(frozen=True, slots=True)
class SelfTestReport:
    version: str
    results: tuple[CheckResult, ...]

    @property
    def failures(self) -> tuple[CheckResult, ...]:
        return tuple(r for r in self.results if r.status == "fail")

    @property
    def warnings(self) -> tuple[CheckResult, ...]:
        return tuple(r for r in self.results if r.status == "warn")

    @property
    def healthy(self) -> bool:
        return not self.failures


def run_self_test() -> SelfTestReport:
    """Run every health check and return an aggregate report."""
    results = tuple(check() for check in ALL_CHECKS)
    return SelfTestReport(version=__version__, results=results)
