"""v3.9 readiness for the Enterprise Evidence Router + Security Workflow Integrations.

The checklist verifies that the v3.9 Evidence Router layer is wired, source-free, preview-first,
and connected to existing CodeTrials proof/report/feed/dashboard/API/SDK/frontend surfaces. No
background daemon runs; exports stay dry-run and confirm-gated; no live network call runs here.
Checks are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.evidence_router.privacy import (
    assert_router_public_artifact,
    check_public_artifact_tree,
)
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.9-evidence-router-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"evidence-router: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"evidence-router: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"evidence-router: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"evidence-router: {name}", "ok", detail)


_ER_MODULES: tuple[str, ...] = (
    "__init__.py", "api.py", "benchmark_suite.py", "common.py", "config.py", "demo_fixture.py",
    "evidence.py", "export_proof.py", "exports.py", "feeds.py", "finding.py", "health.py",
    "normalize.py", "previews.py", "privacy.py", "profiles.py", "reasons.py", "reports.py",
    "routing.py", "store.py",
)

_ER_TESTS: tuple[str, ...] = (
    "test_evidence_router_api_sdk.py", "test_evidence_router_benchmark.py",
    "test_evidence_router_chatops_ticketing.py", "test_evidence_router_cli_config.py",
    "test_evidence_router_demo_fixture.py", "test_evidence_router_docs.py",
    "test_evidence_router_export_proof.py", "test_evidence_router_exports.py",
    "test_evidence_router_finding_evidence.py", "test_evidence_router_health_report_feeds.py",
    "test_evidence_router_incident_github.py", "test_evidence_router_integration_map.py",
    "test_evidence_router_normalize.py", "test_evidence_router_profiles_routing.py",
    "test_evidence_router_security_privacy.py", "test_evidence_router_siem_previews.py",
)

_ER_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.9-evidence-router-integration-map.md",
    "docs/architecture/enterprise-evidence-router.md",
    "docs/architecture/evidence-routing-pipeline.md",
    "docs/architecture/ocsf-ecs-export-model.md",
    "docs/architecture/security-workflow-integrations.md",
    "docs/architecture/export-proof-model.md",
    "docs/security/evidence-router-privacy-boundaries.md",
    "docs/security/integration-export-boundaries.md",
    "docs/security/live-export-confirm-gates.md",
    "docs/demo/evidence-router-demo-script.md",
    "docs/engineering/v3.9-evidence-router-readiness.md",
)

_ER_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/integrations.ts",
    "frontend/components/integrations/routing-graph.tsx",
    "frontend/components/integrations/panels.tsx",
    "frontend/components/integrations/hero.tsx",
    "frontend/app/integrations/page.tsx",
    "frontend/tests/integrations.test.tsx",
)

_ER_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_evidence_router/__init__.py",
    "sdk/typescript/src/evidence-router.ts",
)

_ER_FIXTURES: tuple[str, ...] = (
    "fixtures/evidence_router/findings/control-tower-critical.json",
    "fixtures/evidence_router/findings/exposure-critical-path.json",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v3_9_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.9 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _ER_MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}",
                f"compat/codetrials/evidence_router/{module}"))
    for test in _ER_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _ER_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _ER_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _ER_SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))
    for path in _ER_FIXTURES:
        checks.append(_file_check(repo_root, f"fixture {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_9.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v3_9_app", "v3.9 readiness")),
        _contains_check(repo_root, "evidence-router CLI groups", "compat/codetrials/cli.py",
                        ("evidence_router_app", "evidence_router_preview_app",
                         "evidence_router_export_app", "evidence_router_benchmark_app")),
        _contains_check(repo_root, "config safety invariants",
                        "compat/codetrials/evidence_router/config.py",
                        ("allow_live_exports", "allow_background_delivery",
                         "store_destination_identifiers", "store_webhook_urls")),
        _contains_check(repo_root, "dry-run exports",
                "compat/codetrials/evidence_router/exports.py",
                        ("dry_run", "no network call", "confirm")),
        _contains_check(repo_root, "privacy tree scanner",
                        "compat/codetrials/evidence_router/privacy.py",
                        ("check_public_artifact_tree", "assert_router_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/evidence_router/api.py",
                        ("/api/evidence-router/v1/finding/normalize",
                         "/api/evidence-router/v1/export-proof/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_evidence_router_api",)),
        _contains_check(repo_root, "TypeScript SDK export", "sdk/typescript/src/index.ts",
                        ("./evidence-router.js",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Enterprise Evidence Router", "codetrials evidence-router")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Enterprise Evidence Router", "OCSF")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("no live export", _no_live_check),
    ))
    checks.extend(
        ReadinessCheck(f"evidence-router: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "evidence-router: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("evidence-router: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.evidence_router.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"Evidence Router benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return (
        f"deterministic Evidence Router benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)} "
        "scenarios")


def _demo_pack_privacy_check() -> str:
    from codetrials.evidence_router.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("evidence-router-default")
    if not fixture["proof_valid"]:
        raise ValueError("Evidence Router demo fixture did not produce a valid export proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-evidence-router-readiness-") as tmp:
        out = Path(tmp) / "evidence-router-demo"
        write_demo_pack(out, scenario="evidence-router-default")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "Evidence Router demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "route_state": "route_ready", "artifact_hash": "abc123",
            "severity_bucket": "critical"}
    assert_router_public_artifact(safe, source="v3.9-readiness.json")
    try:
        assert_router_public_artifact(
            {"schema_version": "1.0", "webhook_url": "https://hooks.slack.com/x"},
            source="private-evidence-router.json")
    except ValueError:
        return "public artifact guard rejects raw destinations"
    raise ValueError("raw destination was not rejected")


def _no_live_check() -> str:
    from codetrials.evidence_router.exports import export

    result = export("slack", "security-team", {"payload_hash": "h"}, confirm=True, allow_live=True)
    if result["executed"] is not False:
        raise ValueError("export must never deliver live without an injected transport")
    return "exports never execute live by default (dry-run, confirm-gated)"


def v3_9_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_9_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_9_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.9 readiness (Enterprise Evidence Router)",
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
        "only. No background daemon runs; exports stay dry-run and confirm-gated; no live network "
        "call runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_9_readiness_summary(checks)
    payload = {
        "milestone": "v3.9",
        "name": "Enterprise Evidence Router + Security Workflow Integrations",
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
    assert_router_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v3_9_readiness_markdown(checks)
    assert_router_public_artifact(markdown, source=f"{REPORT_STEM}.md")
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
        "<title>v3.9 Evidence Router readiness</title></head><body>"
        "<h1>CodeTrials v3.9 readiness</h1>"
        "<p>Enterprise Evidence Router + Security Workflow Integrations</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
