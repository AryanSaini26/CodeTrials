"""v3.3 readiness for Agentic Change Assurance + Evidence Graph.

The checklist verifies the v3.3 source-free change assurance surface: backend modules, CLI/API,
frontend Evidence Graph pages, docs, tests, feeds, reports, and release checks. Heavy frontend
command execution is documented as optional guidance here because CI already runs the Python gates
and local Node environments vary; the required checks verify that the scripts and test surfaces
exist.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.3-agentic-change-assurance-readiness"
LEGACY_REPORT_STEM = "v3.3-agentic-change-control-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"change: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path,
    name: str,
    relative: str,
    needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    return ReadinessCheck(
        f"change: {name}", "ok" if ok else "fail",
        f"{relative} contains required markers" if ok else (
            f"{relative} missing {', '.join(missing)}" if path.is_file()
            else f"{relative} missing"),
    )


_CHANGE_MODULES: tuple[str, ...] = (
    "api.py",
    "benchmark_suite.py",
    "common.py",
    "conflicts.py",
    "context.py",
    "demo_fixture.py",
    "demo_pack.py",
    "evidence.py",
    "feeds.py",
    "github_artifacts.py",
    "policy.py",
    "proof.py",
    "provenance.py",
    "reasons.py",
    "record.py",
    "report.py",
    "scanner.py",
    "store.py",
)

_CHANGE_TESTS: tuple[str, ...] = (
    "test_change_api_sdk.py",
    "test_change_benchmark_demo.py",
    "test_change_cli.py",
    "test_change_conflicts.py",
    "test_change_context.py",
    "test_change_demo_pack.py",
    "test_change_docs_batch18.py",
    "test_change_evidence.py",
    "test_change_feeds.py",
    "test_change_github_artifacts.py",
    "test_change_integration_map.py",
    "test_change_policy.py",
    "test_change_proof.py",
    "test_change_provenance.py",
    "test_change_record.py",
    "test_change_report.py",
    "test_change_scanner.py",
)

_CHANGE_FRONTEND: tuple[str, ...] = (
    "frontend/app/change/page.tsx",
    "frontend/app/change/evidence/page.tsx",
    "frontend/app/change/policy/page.tsx",
    "frontend/app/change/scanners/page.tsx",
    "frontend/app/change/conflicts/page.tsx",
    "frontend/app/change/proof/page.tsx",
    "frontend/app/change/demo/page.tsx",
    "frontend/components/change/change-evidence-graph.tsx",
    "frontend/components/change/change-shell.tsx",
    "frontend/components/change/hero.tsx",
    "frontend/components/change/panels.tsx",
    "frontend/lib/data/change.ts",
    "frontend/tests/change.test.tsx",
)

_CHANGE_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.3-agentic-change-control-integration-map.md",
    "docs/engineering/v3.3-agentic-change-assurance-integration-map.md",
    "docs/architecture/agentic-change-assurance.md",
    "docs/architecture/agentic-change-control.md",
    "docs/architecture/agentic-change-evidence-graph.md",
    "docs/architecture/external-scanner-evidence-bridge.md",
    "docs/architecture/change-policy-engine.md",
    "docs/security/change-privacy-boundaries.md",
    "docs/security/change-proof-model.md",
    "docs/security/scanner-evidence-boundaries.md",
    "docs/demo/change-control-demo-script.md",
    "docs/engineering/v3.3-agentic-change-control-readiness.md",
    "docs/engineering/v3.3-agentic-change-assurance-readiness.md",
)


def v3_3_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    for module in _CHANGE_MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                f"compat/codetrials/change/{module}"))

    for test in _CHANGE_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))

    for path in _CHANGE_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))

    for path in _CHANGE_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))

    checks.extend((
        _contains_check(repo_root, "CLI command group", "compat/codetrials/cli.py",
                        ("change_app", "change_feed_app", "change_report",
                         "change_demo_pack")),
        _contains_check(repo_root, "v3.3 CLI namespace", "compat/codetrials/cli.py",
                        ("v3_3_app", "v3.3 readiness")),
        _contains_check(repo_root, "API routes", "compat/codetrials/change/api.py",
                        ("/api/change/v1/record", "/api/change/v1/recommendation")),
        _contains_check(repo_root, "feed adapters", "compat/codetrials/change/feeds.py",
                        ("build_trust_feed", "build_intelligence_feed", "build_console_feed",
                         "validate_aggregate_feed")),
        _contains_check(repo_root, "frontend change routes", "frontend/tests/route-list.ts",
                        ("/change", "/change/evidence", "/change/policy",
                         "/change/scanners", "/change/conflicts", "/change/proof",
                         "/change/demo")),
        _contains_check(repo_root, "README", "README.md",
                        ("Agentic Change Assurance", "codetrials change", "v3.3 readiness")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Agentic Change Assurance", "v3.3")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(ReadinessCheck(
        "change: lint/typecheck/test commands (optional)", "warn",
        "before release run: uv run ruff check .; uv run pyright; uv run pytest; "
        "uv run codetrials release check"))
    checks.append(ReadinessCheck(
        "change: frontend commands (optional)", "warn",
        "before release run in frontend/: npm run lint; npm run typecheck; npm run test; "
        "npm run build"))
    checks.append(ReadinessCheck(
        "change: local smoke test (optional)", "warn",
        "run the docs/demo/change-control-demo-script.md command sequence against local fixtures"))
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "change: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("change: release check", "fail", f"could not run: {error}")


def v3_3_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_3_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_3_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.3 readiness (Agentic Change Assurance + Evidence Graph)",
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
        "Readiness reports are source-free: local paths, public-safe file existence, "
        "bucket/proof coverage, and release-check status only.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_3_readiness_summary(checks)
    payload = {
        "milestone": "v3.3",
        "name": "Agentic Change Assurance + Evidence Graph",
        "summary": summary,
        "checks": [
            {
                "name": c.name,
                "status": c.status,
                "required": not _is_optional(c),
                "detail": c.detail,
            }
            for c in checks
        ],
    }
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (directory / f"{REPORT_STEM}.md").write_text(
        v3_3_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.3 Agentic Change Assurance readiness</title></head><body>"
        "<h1>CodeTrials v3.3 readiness</h1>"
        "<p>Agentic Change Assurance + Evidence Graph</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local file checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    for ext in ("json", "md", "html"):
        source = directory / f"{REPORT_STEM}.{ext}"
        legacy = directory / f"{LEGACY_REPORT_STEM}.{ext}"
        legacy.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return directory
