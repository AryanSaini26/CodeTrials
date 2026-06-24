"""`codetrials doctor`: environment and installation health checks.

Extends the core self-test with environment-level checks (tooling, Docker,
GitHub token, example suite validity) so a user can diagnose a broken setup.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from codetrials import __version__
from codetrials.selftest.checks import ALL_CHECKS, CheckResult


@dataclass(frozen=True, slots=True)
class DoctorReport:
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


def run_doctor(repo_root: Path | None = None) -> DoctorReport:
    """Run core self-test checks plus environment diagnostics."""
    results = [check() for check in ALL_CHECKS]
    results.append(_check_tool("uv", required=False))
    results.append(_check_docker())
    results.append(_check_github_token())
    results.append(_check_example_suite(repo_root))
    return DoctorReport(version=__version__, results=tuple(results))


def _check_tool(name: str, *, required: bool) -> CheckResult:
    path = shutil.which(name)
    if path:
        return CheckResult(name, "ok", path)
    status = "fail" if required else "warn"
    return CheckResult(name, status, f"{name} not found on PATH")


def _check_docker() -> CheckResult:
    if shutil.which("docker") is None:
        return CheckResult(
            "docker", "warn", "docker not found; hardened-docker sandbox unavailable"
        )
    return CheckResult("docker", "ok", "docker CLI present")


def _check_github_token() -> CheckResult:
    if os.environ.get("GITHUB_TOKEN"):
        return CheckResult("github-token", "ok", "GITHUB_TOKEN is set")
    return CheckResult(
        "github-token", "warn", "GITHUB_TOKEN unset; private repos and higher limits unavailable"
    )


def _check_example_suite(repo_root: Path | None) -> CheckResult:
    root = repo_root or Path.cwd()
    candidates = sorted(root.glob("examples/**/*.yaml")) + sorted(root.glob("suites/*.yaml"))
    suite_file = next((path for path in candidates if "suite" in path.name.lower()), None)
    if suite_file is None:
        return CheckResult("example-suite", "warn", "no example suite found to validate")
    try:
        from codetrials.config import load_suite

        load_suite(suite_file)
    except Exception as error:
        return CheckResult("example-suite", "warn", f"{suite_file.name}: {error}")
    return CheckResult("example-suite", "ok", f"{suite_file.name} validates")
