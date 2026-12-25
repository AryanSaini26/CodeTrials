"""v3.2 readiness for the Product Experience + Threat Demo Lab milestone.

v3.2 adds a separate Next.js frontend under ``frontend/`` (the professional product layer). The
Python/FastAPI backend is unchanged. This readiness check verifies the frontend app, its routes,
components, design docs, and tests exist and that the source-free / no-fake-claim guards are in
place. The Node build/lint/typecheck/test run via ``npm`` in ``frontend/`` (optional checks here).
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.2-product-experience-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"product: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...]
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (f"{relative} exposes {', '.join(needles)}" if ok
              else (f"{relative} missing {', '.join(missing)}" if path.is_file()
                    else f"{relative} missing"))
    return ReadinessCheck(f"product: {name}", "ok" if ok else "fail", detail)


# The 13 required product routes -> their Next.js page files.
_ROUTE_PAGES: tuple[tuple[str, str], ...] = (
    ("/", "frontend/app/page.tsx"),
    ("/demo", "frontend/app/demo/page.tsx"),
    ("/demo/risky-agent-session", "frontend/app/demo/risky-agent-session/page.tsx"),
    ("/demo/mcp-tool-risk", "frontend/app/demo/mcp-tool-risk/page.tsx"),
    ("/console", "frontend/app/console/page.tsx"),
    ("/console/setup", "frontend/app/console/setup/page.tsx"),
    ("/console/sessions", "frontend/app/console/sessions/page.tsx"),
    ("/console/incidents", "frontend/app/console/incidents/page.tsx"),
    ("/console/trust", "frontend/app/console/trust/page.tsx"),
    ("/console/evidence", "frontend/app/console/evidence/page.tsx"),
    ("/reports", "frontend/app/reports/page.tsx"),
    ("/proof", "frontend/app/proof/page.tsx"),
    ("/docs/start-here", "frontend/app/docs/start-here/page.tsx"),
)

_COMPONENTS: tuple[str, ...] = (
    "badges.tsx", "source-free-banner.tsx", "privacy-boundary-card.tsx",
    "recommended-action-rail.tsx", "product-console-preview.tsx", "evidence-chain.tsx",
    "console-card.tsx", "site-header.tsx", "site-footer.tsx", "incident-timeline.tsx",
    "trust-score-card.tsx", "evidence-panel.tsx", "report-card.tsx", "proof-viewer.tsx",
    "demo/threat-timeline.tsx", "demo/demo-step-panel.tsx", "demo/agent-risk-graph.tsx",
    "console/console-shell.tsx",
)

_DESIGN_DOCS: tuple[str, ...] = (
    "frontend-brief", "design-system", "product-narrative", "ui-reference-map",
    "component-inventory", "visual-qa-checklist", "source-free-ui-rules",
)

_FRONTEND_TESTS: tuple[str, ...] = (
    "privacy.test.ts", "components.test.tsx", "landing.test.tsx", "demo.test.tsx",
    "console.test.tsx", "proof-reports.test.tsx", "docs.test.tsx",
    "routes.spec.ts", "privacy.spec.ts", "screenshots.spec.ts",
)


def v3_2_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    # Scaffold.
    for name, rel in (
        ("package.json", "frontend/package.json"),
        ("next config", "frontend/next.config.ts"),
        ("tailwind config", "frontend/tailwind.config.ts"),
        ("tsconfig", "frontend/tsconfig.json"),
        ("eslint config", "frontend/eslint.config.mjs"),
        ("playwright config", "frontend/playwright.config.ts"),
        ("vitest config", "frontend/vitest.config.ts"),
        ("root layout", "frontend/app/layout.tsx"),
        ("globals css", "frontend/app/globals.css"),
        ("design tokens", "frontend/lib/design/tokens.ts"),
        ("privacy guard", "frontend/lib/privacy.ts"),
        ("demo fixtures", "frontend/lib/data/demo.ts"),
        ("view-model types", "frontend/lib/data/types.ts"),
    ):
        checks.append(_file_check(repo_root, name, rel))

    # Routes.
    for route, rel in _ROUTE_PAGES:
        checks.append(_file_check(repo_root, f"route {route}", rel))

    # Components.
    for component in _COMPONENTS:
        checks.append(_file_check(repo_root, f"component {component}",
                                  f"frontend/components/{component}"))

    # Design docs + CONTRIBUTING.md.
    for doc in _DESIGN_DOCS:
        checks.append(_file_check(repo_root, f"design doc {doc}", f"docs/design/{doc}.md"))
    checks.append(_file_check(repo_root, "CONTRIBUTING.md", "CONTRIBUTING.md"))

    # Frontend tests.
    for test in _FRONTEND_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"frontend/tests/{test}"))

    # Content / guard checks.
    checks.extend((
        _contains_check(repo_root, "next.js stack", "frontend/package.json",
                        ("next", "react", "tailwindcss", "@xyflow/react", "framer-motion",
                         "@playwright/test")),
        _contains_check(repo_root, "dark graphite tokens", "frontend/lib/design/tokens.ts",
                        ("#070A0F", "#36E4FF")),
        _contains_check(repo_root, "source-free guard", "frontend/lib/privacy.ts",
                        ("FORBIDDEN_KEYS", "FAKE_CLAIM_PHRASES", "assertSourceFree")),
        _contains_check(repo_root, "source-free UI rules doc",
                        "docs/design/source-free-ui-rules.md",
                        ("Never show", "Allowed", "source-free")),
        _contains_check(repo_root, "frontend brief stack decision",
                        "docs/design/frontend-brief.md",
                        ("Next.js", "consumes existing APIs")),
        _contains_check(repo_root, "CONTRIBUTING.md frontend rules", "CONTRIBUTING.md",
                        ("Never show forbidden private data", "Never add fake claims")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_frontend_build())
    checks.append(_optional_backend_untouched())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "product: release check", "ok" if report.ok else "fail",
            "all backend release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("product: release check", "fail", f"could not run: {error}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Product Experience", "frontend/", "npm run")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "product: README", "ok" if ok else "fail",
        "v3.2 product frontend documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Product Experience" in text
    return ReadinessCheck(
        "product: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_frontend_build() -> ReadinessCheck:
    return ReadinessCheck(
        "product: frontend build/test (optional)", "warn",
        "run `npm install && npm run lint && npm run typecheck && npm run test && npm run build` "
        "in frontend/ (Node toolchain, outside pytest)")


def _optional_backend_untouched() -> ReadinessCheck:
    return ReadinessCheck(
        "product: backend untouched (optional)", "warn",
        "the frontend consumes existing APIs/demo artifacts only; no backend logic moved into "
        "Next.js")


def v3_2_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v3_2_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_2_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.2 readiness (Product Experience + Threat Demo Lab)",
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
    lines.extend(("", "Reports contain only local paths and public-safe details."))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_2_readiness_summary(checks)
    payload = {
        "milestone": "v3.2",
        "name": "Product Experience + Threat Demo Lab",
        "summary": summary,
        "checks": [
            {"name": c.name, "status": c.status, "required": not _is_optional(c),
             "detail": c.detail}
            for c in checks
        ],
    }
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (directory / f"{REPORT_STEM}.md").write_text(
        v3_2_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.2 Product Experience readiness</title></head><body>"
        "<h1>CodeTrials v3.2 readiness</h1>"
        "<p>Product Experience + Threat Demo Lab</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local file checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
