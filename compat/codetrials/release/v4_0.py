"""v4.0 readiness for the Paid Pilot Appliance + AI Agent Security Assessment.

The checklist verifies that the v4.0 pilot/assessment layer is wired, source-free, self-hosted/
local-first, and connected to the existing v3.x proof/report/API/SDK/frontend surfaces. No Docker
runs; appliance lifecycle and live connectors stay dry-run and confirm-gated; no live network call
runs during readiness. Checks are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    check_public_artifact_tree,
)
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.0-paid-pilot-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"pilot: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} contains required markers" if ok
        else (f"{relative} missing {', '.join(missing)}" if path.is_file()
              else f"{relative} missing"))
    return ReadinessCheck(f"pilot: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"pilot: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"pilot: {name}", "ok", detail)


_MODULES: tuple[str, ...] = (
    "__init__.py", "api.py", "benchmark_suite.py", "common.py", "compose.py", "config.py",
    "connect.py", "demo_fixture.py", "findings.py", "health.py", "lifecycle.py", "privacy.py",
    "proof.py", "reasons.py", "remediation.py", "reports.py", "review.py", "run.py", "scope.py",
    "security_review.py", "store.py", "success.py",
)

_TESTS: tuple[str, ...] = (
    "test_pilot_appliance_api_sdk.py", "test_pilot_appliance_benchmark.py",
    "test_pilot_appliance_cli_storage.py", "test_pilot_appliance_config_compose.py",
    "test_pilot_appliance_demo_fixture.py", "test_pilot_appliance_docs.py",
    "test_pilot_appliance_evidence_proof.py", "test_pilot_appliance_findings_review.py",
    "test_pilot_appliance_integration_map.py", "test_pilot_appliance_lifecycle_health.py",
    "test_pilot_appliance_remediation.py", "test_pilot_appliance_reports.py",
    "test_pilot_appliance_run.py", "test_pilot_appliance_scope_connect.py",
    "test_pilot_appliance_security_privacy.py", "test_pilot_appliance_security_review.py",
    "test_pilot_appliance_success.py",
)

_DOCS: tuple[str, ...] = (
    "docs/engineering/v4.0-pilot-appliance-integration-map.md",
    "docs/architecture/paid-pilot-appliance.md",
    "docs/architecture/ai-agent-security-assessment-workflow.md",
    "docs/architecture/assessment-finding-review-model.md",
    "docs/architecture/pilot-success-metrics.md",
    "docs/security/pilot-appliance-privacy-boundaries.md",
    "docs/security/security-review-package-model.md",
    "docs/security/pilot-deployment-boundaries.md",
    "docs/demo/paid-pilot-demo-script.md",
    "docs/sales/ai-agent-security-assessment-offer.md",
    "docs/sales/continuous-monitoring-renewal-path.md",
    "docs/engineering/v4.0-paid-pilot-readiness.md",
)

_DEPLOY: tuple[str, ...] = (
    "deploy/pilot/compose.yaml", "deploy/pilot/compose.local.yaml", "deploy/pilot/.env.example",
    "deploy/pilot/README.md", "deploy/pilot/scripts/pilot-up.sh",
    "deploy/pilot/scripts/pilot-down.sh", "deploy/pilot/scripts/pilot-doctor.sh",
)

_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/assessment.ts",
    "frontend/components/assessment/workflow-stepper.tsx",
    "frontend/components/assessment/panels.tsx",
    "frontend/components/assessment/hero.tsx",
    "frontend/app/assessment/page.tsx",
    "frontend/tests/assessment.test.tsx",
)

_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_assessment/__init__.py",
    "sdk/typescript/src/assessment.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v4_0_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v4.0 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}",
                f"compat/codetrials/pilot_appliance/{module}"))
    for test in _TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _DEPLOY:
        checks.append(_file_check(repo_root, f"deploy {Path(path).name}", path))
    for path in _FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v4_0.py"),
        _file_check(repo_root, "scope fixture",
                    "fixtures/pilot_appliance/scope/assessment-scope.yaml"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v4_0_app", "v4.0 readiness")),
        _contains_check(repo_root, "pilot/assessment CLI groups", "compat/codetrials/cli.py",
                        ("pilot_appliance_app", "assessment_app", "assessment_benchmark_app")),
        _contains_check(repo_root, "appliance config safety invariants",
                        "compat/codetrials/pilot_appliance/config.py",
                        ("allow_live_connectors", "allow_live_exports", "allow_background_jobs")),
        _contains_check(repo_root, "dry-run lifecycle",
                        "compat/codetrials/pilot_appliance/lifecycle.py",
                        ("dry_run", "confirm", "never runs Docker")),
        _contains_check(repo_root, "privacy tree scanner",
                        "compat/codetrials/pilot_appliance/privacy.py",
                        ("check_public_artifact_tree", "assert_pilot_public_artifact")),
        _contains_check(repo_root, "assessment API endpoints",
                        "compat/codetrials/pilot_appliance/api.py",
                        ("/api/assessment/v1/run", "/api/assessment/v1/proof/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_assessment_api",)),
        _contains_check(repo_root, "TypeScript SDK export", "sdk/typescript/src/index.ts",
                        ("./assessment.js",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Paid Pilot Appliance", "codetrials assessment")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Paid Pilot Appliance", "Security Assessment")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("no live lifecycle or connector", _no_live_check),
    ))
    checks.extend(
        ReadinessCheck(f"pilot: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "pilot: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("pilot: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.pilot_appliance.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"assessment benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return f"deterministic assessment benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}"


def _demo_pack_privacy_check() -> str:
    from codetrials.pilot_appliance.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("assessment-default")
    if not fixture["proof_valid"]:
        raise ValueError("assessment demo fixture did not produce a valid proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-pilot-readiness-") as tmp:
        out = Path(tmp) / "assessment-demo"
        write_demo_pack(out, scenario="assessment-default")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "assessment demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "state": "assessment_ready", "artifact_hash": "abc123",
            "risk_bucket": "critical"}
    assert_pilot_public_artifact(safe, source="v4.0-readiness.json")
    try:
        assert_pilot_public_artifact(
            {"schema_version": "1.0", "webhook_url": "https://hooks.slack.com/x"},
            source="private-pilot.json")
    except ValueError:
        return "public artifact guard rejects raw connectors/destinations"
    raise ValueError("raw connector was not rejected")


def _no_live_check() -> str:
    from codetrials.pilot_appliance.lifecycle import lifecycle

    result = lifecycle("start", confirm=True)
    if result["executed"] is not False:
        raise ValueError("lifecycle must never execute without an injected runner")
    reset = lifecycle("reset")
    if reset["executed"] is not False:
        raise ValueError("reset must be dry-run/confirm-gated")
    return "appliance lifecycle never runs Docker by default (dry-run, confirm-gated)"


def v4_0_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_0_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v4_0_readiness_summary(checks)
    lines = [
        "# CodeTrials v4.0 readiness (Paid Pilot Appliance + Assessment)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |")
    lines.extend((
        "",
        "Readiness reports are source-free: file presence, public-safe categories, hashes, reason "
        "codes, deterministic benchmark status, demo-pack privacy status, and release-check status "
        "only. No Docker runs; appliance lifecycle and live connectors stay dry-run and "
        "confirm-gated; no live network call runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v4_0_readiness_summary(checks)
    payload = {
        "milestone": "v4.0",
        "name": "Paid Pilot Appliance + AI Agent Security Assessment",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no source, connectors, webhook URLs, names, URLs, "
            "repo/branch/org names, paths, emails, usernames, secrets, tokens, or cloud/IAM ids"
        ),
    }
    assert_pilot_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v4_0_readiness_markdown(checks)
    assert_pilot_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.0 Paid Pilot readiness</title></head><body>"
        "<h1>CodeTrials v4.0 readiness</h1>"
        "<p>Paid Pilot Appliance + AI Agent Security Assessment</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
