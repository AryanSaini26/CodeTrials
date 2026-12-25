"""`codetrials release check` — validate the project is ready to show users.

Runs in-process validations (no recursive pytest): redaction safety, the demo
flow, the GitHub Action sample, the self-hosted compose config, the example
suite, and the README call-to-action.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ReleaseCheck:
    name: str
    ok: bool
    detail: str


@dataclass(frozen=True, slots=True)
class ReleaseReport:
    checks: tuple[ReleaseCheck, ...]

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)

    @property
    def failures(self) -> tuple[ReleaseCheck, ...]:
        return tuple(check for check in self.checks if not check.ok)


def run_release_check(repo_root: Path) -> ReleaseReport:
    """Run all release-readiness checks."""
    checks = [
        _redaction(),
        _demo(),
        _github_action(),
        _compose(repo_root),
        _example_suite(repo_root),
        _readme_cta(repo_root),
        _self_test(),
    ]
    return ReleaseReport(checks=tuple(checks))


def _redaction() -> ReleaseCheck:
    from codetrials.security.review import run_redaction_test

    result = run_redaction_test()
    return ReleaseCheck("redaction", result.passed, "; ".join(result.checks or result.problems))


def _demo() -> ReleaseCheck:
    from codetrials.demo import run_scenario

    with tempfile.TemporaryDirectory() as directory:
        try:
            result = run_scenario(Path(directory), "risky-pr")
        except Exception as error:  # pragma: no cover - defensive
            return ReleaseCheck("demo", False, f"demo failed: {error}")
    ok = result.verdict == "block" and result.report_path.name == "report.html"
    return ReleaseCheck("demo", ok, f"risky-pr verdict={result.verdict}")


def _github_action() -> ReleaseCheck:
    import yaml

    from codetrials.integrations.github_actions import render_github_actions

    try:
        document = yaml.safe_load(render_github_actions())
    except yaml.YAMLError as error:
        return ReleaseCheck("github-action", False, f"invalid YAML: {error}")
    ok = isinstance(document, dict) and "jobs" in document
    return ReleaseCheck("github-action", ok, "workflow renders and parses")


def _compose(repo_root: Path) -> ReleaseCheck:
    import yaml

    path = repo_root / "deploy" / "self-hosted" / "docker-compose.yml"
    if not path.is_file():
        return ReleaseCheck("compose", False, "deploy/self-hosted/docker-compose.yml missing")
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return ReleaseCheck("compose", False, f"invalid YAML: {error}")
    ok = isinstance(document, dict) and "services" in document
    return ReleaseCheck("compose", ok, "self-hosted compose is valid")


def _example_suite(repo_root: Path) -> ReleaseCheck:
    candidates = sorted(repo_root.glob("examples/**/*.yaml"))
    suite_file = next((p for p in candidates if "suite" in p.name.lower()), None)
    if suite_file is None:
        return ReleaseCheck("example-suite", True, "no example suite to validate (skipped)")
    try:
        from codetrials.config import load_suite

        load_suite(suite_file)
    except Exception as error:
        return ReleaseCheck("example-suite", False, f"{suite_file.name}: {error}")
    return ReleaseCheck("example-suite", True, f"{suite_file.name} validates")


def _readme_cta(repo_root: Path) -> ReleaseCheck:
    readme = repo_root / "README.md"
    if not readme.is_file():
        return ReleaseCheck("readme-cta", False, "README.md missing")
    text = readme.read_text(encoding="utf-8").lower()
    ok = "private-benchmark" in text or "private benchmark" in text
    return ReleaseCheck("readme-cta", ok, "README has a private-benchmark CTA")


def _self_test() -> ReleaseCheck:
    from codetrials.selftest import run_self_test

    report = run_self_test()
    return ReleaseCheck("self-test", report.healthy, f"{len(report.failures)} failure(s)")
