"""v3.8 readiness for Continuous Agentic Exposure Management (Control Tower).

The checklist verifies that the v3.8 Control Tower layer is wired, source-free, fixture-first, and
connected to existing CodeTrials proof/report/feed/dashboard/API surfaces. No background daemon
runs; alert/ticket exports and remediation stay dry-run and confirm-gated; no live network call
runs during readiness. Checks are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.control_tower.privacy import (
    assert_control_tower_public_artifact,
    check_public_artifact_tree,
)
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.8-control-tower-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"control-tower: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"control-tower: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"control-tower: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"control-tower: {name}", "ok", detail)


_CT_MODULES: tuple[str, ...] = (
    "__init__.py", "adapters.py", "api.py", "benchmark_suite.py", "common.py", "config.py",
    "controls.py", "demo_fixture.py", "digests.py", "drift.py", "evidence.py", "exports.py",
    "feeds.py", "mobilization.py", "privacy.py", "proof.py", "reasons.py", "reports.py",
    "schedule.py", "slo.py", "snapshot.py", "store.py", "trends.py", "triage.py",
)

_CT_TESTS: tuple[str, ...] = (
    "test_control_tower_api_sdk.py", "test_control_tower_benchmark.py",
    "test_control_tower_cli_config.py", "test_control_tower_controls_slo.py",
    "test_control_tower_demo_fixture.py", "test_control_tower_digests_schedule.py",
    "test_control_tower_docs.py", "test_control_tower_drift.py",
    "test_control_tower_evidence_proof.py", "test_control_tower_feeds.py",
    "test_control_tower_integration_map.py", "test_control_tower_mobilization_exports.py",
    "test_control_tower_reports.py", "test_control_tower_security_privacy.py",
    "test_control_tower_snapshot.py", "test_control_tower_trends_triage.py",
)

_CT_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.8-control-tower-integration-map.md",
    "docs/architecture/continuous-agentic-exposure-management.md",
    "docs/architecture/control-tower-snapshot-engine.md",
    "docs/architecture/risk-drift-detector.md",
    "docs/architecture/continuous-control-validation.md",
    "docs/architecture/agentic-policy-slo.md",
    "docs/architecture/alert-ticket-export-boundaries.md",
    "docs/security/control-tower-privacy-boundaries.md",
    "docs/security/control-tower-export-boundaries.md",
    "docs/demo/control-tower-demo-script.md",
    "docs/engineering/v3.8-control-tower-readiness.md",
)

_CT_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/control-tower.ts",
    "frontend/components/control-tower/risk-drift-timeline.tsx",
    "frontend/components/control-tower/panels.tsx",
    "frontend/app/control-tower/page.tsx",
    "frontend/tests/control-tower.test.tsx",
)

_CT_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_control_tower/__init__.py",
    "sdk/typescript/src/control-tower.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v3_8_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.8 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _CT_MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}", f"compat/codetrials/control_tower/{module}"))
    for test in _CT_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _CT_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _CT_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _CT_SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "source-free snapshot fixture",
                    "fixtures/control_tower/snapshots/previous.json"),
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_8.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v3_8_app", "v3.8 readiness")),
        _contains_check(repo_root, "control-tower CLI groups", "compat/codetrials/cli.py",
                        ("control_tower_app", "control_tower_snapshot_app",
                         "control_tower_drift_app", "control_tower_proof_app",
                         "control_tower_benchmark_app")),
        _contains_check(repo_root, "config safety invariants",
                        "compat/codetrials/control_tower/config.py",
                        ("allow_background_daemon", "allow_live_exports",
                         "allow_live_remediation")),
        _contains_check(repo_root, "dry-run exports", "compat/codetrials/control_tower/exports.py",
                        ("dry_run", "no live call", "confirm")),
        _contains_check(repo_root, "privacy tree scanner",
                        "compat/codetrials/control_tower/privacy.py",
                        ("check_public_artifact_tree", "assert_control_tower_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/control_tower/api.py",
                        ("/api/control-tower/v1/snapshot/create",
                         "/api/control-tower/v1/proof/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_control_tower_api",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Continuous Agentic Exposure Management", "codetrials control-tower")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Continuous Agentic Exposure Management", "risk drift")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("no live export or remediation", _no_live_check),
    ))
    checks.extend(
        ReadinessCheck(f"control-tower: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "control-tower: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("control-tower: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.control_tower.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"Control Tower benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return (
        f"deterministic Control Tower benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)} "
        "scenarios")


def _demo_pack_privacy_check() -> str:
    from codetrials.control_tower.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("control-tower-default")
    if not fixture["proof_valid"]:
        raise ValueError("Control Tower demo fixture did not produce a valid proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-control-tower-readiness-") as tmp:
        out = Path(tmp) / "control-tower-demo"
        write_demo_pack(out, scenario="control-tower-default")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "Control Tower demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "state": "control_tower_healthy", "artifact_hash": "abc123",
            "drift_severity_bucket": "critical"}
    assert_control_tower_public_artifact(safe, source="v3.8-readiness.json")
    try:
        assert_control_tower_public_artifact(
            {"schema_version": "1.0", "webhook_url": "https://hooks.slack.com/x"},
            source="private-control-tower.json")
    except ValueError:
        return "public artifact guard rejects raw destinations"
    raise ValueError("raw destination was not rejected")


def _no_live_check() -> str:
    from codetrials.control_tower.exports import export
    from codetrials.control_tower.mobilization import apply_plan, build_plan

    export_result = export(
        "alert", "slack", {"artifact_hash": "h"}, confirmed=True, allow_live=True)
    if export_result["executed"] is not False:
        raise ValueError("export must never deliver live")
    apply_result = apply_plan(build_plan({"items": []}), confirmed=True, allow_live=True)
    if apply_result["executed"] is not False:
        raise ValueError("remediation apply must never execute live")
    return "exports and remediation never execute live (dry-run, confirm-gated)"


def v3_8_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_8_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_8_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.8 readiness (Continuous Agentic Exposure — Control Tower)",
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
        "only. No background daemon runs; alert/ticket exports and remediation stay dry-run and "
        "confirm-gated; no live network call runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_8_readiness_summary(checks)
    payload = {
        "milestone": "v3.8",
        "name": "Continuous Agentic Exposure Management (Control Tower)",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no source, destinations, webhook URLs, names, URLs, "
            "repo/branch/org names, paths, emails, usernames, secrets, tokens, or cloud/IAM ids"
        ),
    }
    assert_control_tower_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v3_8_readiness_markdown(checks)
    assert_control_tower_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td>"
        f"<td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.8 Control Tower readiness</title></head><body>"
        "<h1>CodeTrials v3.8 readiness</h1>"
        "<p>Continuous Agentic Exposure Management (Control Tower)</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
