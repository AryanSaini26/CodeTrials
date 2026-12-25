"""v3.4 readiness for the Live GitHub App + CI Pilot Bridge.

The checklist verifies that the v3.4 bridge is present, source-free, fixture-first, and wired to
the existing v3.3 Agentic Change Assurance system. Expensive command execution stays in CI/local
release gates; this readiness command records those commands as optional reminders and runs cheap,
deterministic checks that are safe inside tests.
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.live.privacy import assert_live_public_artifact
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.4-live-github-ci-pilot-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"live: {name}",
        "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing",
    )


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
    detail = (
        f"{relative} contains required markers"
        if ok
        else f"{relative} missing {', '.join(missing)}"
        if path.is_file()
        else f"{relative} missing"
    )
    return ReadinessCheck(f"live: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"live: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"live: {name}", "ok", detail)


_LIVE_MODULES: tuple[str, ...] = (
    "__init__.py",
    "api.py",
    "assurance.py",
    "benchmark_suite.py",
    "change_adapter.py",
    "checks.py",
    "ci.py",
    "comments.py",
    "config.py",
    "events.py",
    "github_app.py",
    "github_config.py",
    "health.py",
    "pilot_package.py",
    "privacy.py",
    "scanner.py",
    "store.py",
    "webhook.py",
)

_LIVE_TESTS: tuple[str, ...] = (
    "test_live_api_sdk.py",
    "test_live_benchmark_suite.py",
    "test_live_check_comment_preview.py",
    "test_live_ci_bridge.py",
    "test_live_cli_config.py",
    "test_live_docs.py",
    "test_live_events_adapter.py",
    "test_live_github_config.py",
    "test_live_health_pilot_package.py",
    "test_live_integration_map.py",
    "test_live_scanner_assurance.py",
    "test_live_security_privacy.py",
    "test_live_webhook.py",
)

_LIVE_FRONTEND: tuple[str, ...] = (
    "frontend/app/live/page.tsx",
    "frontend/app/live/github/page.tsx",
    "frontend/app/live/webhooks/page.tsx",
    "frontend/app/live/ci/page.tsx",
    "frontend/app/live/runs/page.tsx",
    "frontend/app/live/readiness/page.tsx",
    "frontend/components/live/live-shell.tsx",
    "frontend/components/live/panels.tsx",
    "frontend/lib/data/live.ts",
    "frontend/tests/live.test.tsx",
    "frontend/tests/route-list.ts",
)

_LIVE_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.4-live-integration-map.md",
    "docs/architecture/live-github-ci-pilot-bridge.md",
    "docs/architecture/github-app-live-flow.md",
    "docs/architecture/ci-assurance-bridge.md",
    "docs/security/live-github-privacy-boundaries.md",
    "docs/security/github-app-permissions.md",
    "docs/demo/live-pilot-demo-script.md",
    "docs/engineering/v3.4-live-github-ci-pilot-readiness.md",
)

_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_live/__init__.py",
    "sdk/typescript/src/live.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("release check command (optional)", "run `uv run codetrials release check` before release"),
    ("frontend lint (optional)", "run `npm run lint` in frontend/ before release"),
    ("frontend typecheck (optional)", "run `npm run typecheck` in frontend/ before release"),
    ("frontend tests (optional)", "run `npm run test` in frontend/ before release"),
    ("frontend build (optional)", "run `npm run build` in frontend/ before release"),
    ("Playwright checks (optional)", "run `npx playwright test` in frontend/ before release"),
)


def v3_4_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.4 readiness checklist."""

    checks: list[ReadinessCheck] = []

    for module in _LIVE_MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                f"compat/codetrials/live/{module}"))

    for test in _LIVE_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))

    for path in _LIVE_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))

    for path in _LIVE_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))

    for path in _SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_4.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v3_4_app", "v3.4 readiness")),
        _contains_check(repo_root, "live CLI groups", "compat/codetrials/cli.py",
                        ("live_app", "live_benchmark_app", "live_github_app",
                         "live_assurance_app")),
        _contains_check(repo_root, "v3.3 assurance reuse", "compat/codetrials/live/assurance.py",
                        ("codetrials.change.policy", "codetrials.change.proof",
                         "codetrials.change.evidence")),
        _contains_check(repo_root, "source-free storage guard", "compat/codetrials/live/store.py",
                        ("assert_live_public_artifact", "save_latest")),
        _contains_check(repo_root, "dry-run confirm gate", "compat/codetrials/live/checks.py",
                        ("dry_run", "confirm", "check_publish_confirm_required")),
        _contains_check(repo_root, "PR comment confirm gate", "compat/codetrials/live/comments.py",
                        ("dry_run", "confirm", "pr_comment_publish_confirm_required")),
        _contains_check(repo_root, "frontend live routes", "frontend/tests/route-list.ts",
                        ("/live", "/live/github", "/live/webhooks", "/live/ci",
                         "/live/runs", "/live/readiness")),
        _contains_check(repo_root, "API routes", "compat/codetrials/live/api.py",
                        ("/api/live/v1/webhook/normalize", "/api/live/v1/assurance",
                         "/api/live/v1/readiness")),
        _contains_check(repo_root, "README", "README.md",
                        ("Live GitHub App + CI Pilot Bridge", "codetrials live",
                         "v3.4 readiness")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Live GitHub App + CI Pilot Bridge", "v3.4 readiness")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("GitHub manifest tests", _manifest_check),
        _call_check("live config tests", _config_check),
        _call_check("privacy and fake-claim tests", _privacy_check),
        _call_check("benchmark suite", _benchmark_check),
    ))
    checks.extend(
        ReadinessCheck(f"live: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS
    )
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "live: release check",
            "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("live: release check", "fail", f"could not run: {error}")


def _manifest_check() -> str:
    from codetrials.live.github_app import build_manifest, validate_manifest

    manifest = build_manifest("observe-only")
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    permissions = cast("dict[str, object]", manifest["default_permissions"])
    if any(value == "write" for value in permissions.values()):
        raise ValueError("observe-only manifest requested write permissions")
    return "least-privilege observe-only GitHub App manifest validates"


def _config_check() -> str:
    from codetrials.live.config import parse_config, render_config
    from codetrials.live.github_config import default_config as default_github_config
    from codetrials.live.github_config import render_config as render_github_config

    live = parse_config(render_config())
    github_text = render_github_config(default_github_config())
    if live.allow_live_publish:
        raise ValueError("live config allows publishing")
    if "webhook_secret_env" not in github_text or "private_key_path" not in github_text:
        raise ValueError("GitHub config does not describe secret indirection")
    assert_live_public_artifact(github_text, source="github-config.yaml")
    return "live/GitHub config keeps live publish disabled and stores secret references only"


def _privacy_check() -> str:
    safe = {
        "schema_version": "3.4",
        "state": "readiness_ready",
        "event_hash": "abc123",
        "source_free": True,
    }
    assert_live_public_artifact(safe, source="v3.4-readiness.json")
    try:
        assert_live_public_artifact(
            "Trusted by Fortune 500 teams with guaranteed compliance.",
            source="fake-claim.md",
        )
    except ValueError:
        return "public artifact guard rejects raw/private payloads and unsupported claims"
    raise ValueError("fake claim was not rejected")


def _benchmark_check() -> str:
    from codetrials.live.benchmark_suite import BENCHMARK_SCENARIOS, run_live_benchmark

    cases = run_live_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"live benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return f"deterministic live benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)} scenarios"


def v3_4_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_4_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_4_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.4 readiness (Live GitHub App + CI Pilot Bridge)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | "
            f"{check.detail.replace('|', '/')} |"
        )
    lines.extend((
        "",
        "Readiness reports are source-free: file presence, public-safe categories, hashes, "
        "reason codes, benchmark status, and release-check status only. Live publishing is "
        "dry-run by default and requires explicit confirm for external actions.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_4_readiness_summary(checks)
    payload = {
        "milestone": "v3.4",
        "name": "Live GitHub App + CI Pilot Bridge",
        "summary": summary,
        "checks": [
            {
                "name": check.name,
                "status": check.status,
                "required": not _is_optional(check),
                "detail": check.detail,
            }
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no raw GitHub payloads, source, diffs, prompts, "
            "logs, credentials, repo identifiers, contact identifiers, or fake claims"
        ),
    }
    assert_live_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown = v3_4_readiness_markdown(checks)
    assert_live_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td>"
        f"<td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.4 Live GitHub + CI Pilot Bridge readiness</title></head><body>"
        "<h1>CodeTrials v3.4 readiness</h1>"
        "<p>Live GitHub App + CI Pilot Bridge</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free readiness report generated from local checks only.</em></p>"
        "</body></html>\n"
    )
    assert_live_public_artifact(document, source=f"{REPORT_STEM}.html")
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
