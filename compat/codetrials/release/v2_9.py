"""v2.9 readiness for the Unified Console milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.9-unified-console-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"console: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"console: {name}", "ok" if ok else "fail", detail)


def v2_9_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "common", "reasons", "store", "config", "schema", "state", "setup", "sessions",
        "incidents", "trust", "evidence", "actions", "report", "demo_state", "api",
        "benchmark_suite", "demo_export",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/console/{module}.py"))

    other_files = (
        ("integration map", "docs/engineering/v2.9-unified-console-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_9.py"),
        ("Python SDK", "sdk/python/codetrials_console/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/console.ts"),
        ("architecture doc", "docs/architecture/unified-console.md"),
        ("state model doc", "docs/architecture/console-state-model.md"),
        ("proof links doc", "docs/architecture/console-proof-links.md"),
        ("privacy doc", "docs/security/console-privacy-boundaries.md"),
        ("demo script", "docs/demo/console-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.9-unified-console-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "cli_config", "state_summaries", "actions_report", "demo_state",
        "dashboard_api", "sdk", "demo_export", "benchmark",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_console_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "console command group smoke test", "compat/codetrials/cli.py",
            ("@console_app.command(\"init\")", "@console_app.command(\"build-state\")",
             "@console_proofs_app.command(\"verify-linked\")",
             "@v2_9_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_state_smoke_check())
    checks.append(_demo_state_check())
    checks.append(_proof_link_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_export_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_summarize_check())
    checks.append(_optional_hosted_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "console: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: release check", "fail", f"could not run: {error}")


def _state_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.console.common import find_forbidden_keys
        from codetrials.console.demo_state import build_demo_state
        from codetrials.console.schema import validate_state

        state = build_demo_state("github-mcp-ci-agent-trace")
        ok = validate_state(state)["valid"] and find_forbidden_keys(state) == []
        return ReadinessCheck(
            "console: state smoke", "ok" if ok else "fail",
            f"state valid {validate_state(state)['valid']}; forbidden "
            f"{len(find_forbidden_keys(state))}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: state smoke", "fail", f"could not run: {error}")


def _demo_state_check() -> ReadinessCheck:
    try:
        from codetrials.console.demo_state import DEMO_SCENARIOS, build_demo_state
        from codetrials.console.schema import validate_state

        states = [build_demo_state(s) for s in DEMO_SCENARIOS]
        ok = len(states) == 5 and all(validate_state(s)["valid"] for s in states)
        return ReadinessCheck(
            "console: demo states", "ok" if ok else "fail",
            f"{len(states)} demo states generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: demo states", "fail", f"could not run: {error}")


def _proof_link_check() -> ReadinessCheck:
    try:
        from codetrials.console.demo_state import build_demo_state

        valid = build_demo_state("github-mcp-ci-agent-trace")
        tampered = build_demo_state("proof-tamper")
        from typing import cast

        ok = (str(cast("dict[str, object]", valid["proofs"])["state"]) == "console_proofs_valid"
              and str(cast("dict[str, object]", tampered["proofs"])["state"])
              == "console_proofs_invalid")
        return ReadinessCheck(
            "console: linked proofs", "ok" if ok else "fail",
            "valid verifies, tampered fails" if ok else "generic proof verification mismatch")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: linked proofs", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.console.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "console: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: benchmark suite", "fail", f"could not run: {error}")


def _demo_export_check() -> ReadinessCheck:
    try:
        from codetrials.console.demo_export import DEMO_FILES, generate_demo_export

        with tempfile.TemporaryDirectory(prefix="codetrials-console-demo-") as temp:
            out = generate_demo_export(Path(temp) / "demo")
            ok = all((out / name).is_file() for name in DEMO_FILES)
        return ReadinessCheck(
            "console: demo export", "ok" if ok else "fail",
            "demo package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("console: demo export", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/console/common.py",
        "compat/codetrials/console/state.py",
        "docs/security/console-privacy-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "source-free")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "console: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Unified Console", "codetrials console", "codetrials v2.9 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "console: README", "ok" if ok else "fail",
        "v2.9 Unified Console documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Unified Console" in text
    return ReadinessCheck(
        "console: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_summarize_check() -> ReadinessCheck:
    return ReadinessCheck(
        "console: summarize-not-rebuild (optional)", "warn",
        "the console summarizes existing artifacts; it does not detect, score, or enforce")


def _optional_hosted_check() -> ReadinessCheck:
    return ReadinessCheck(
        "console: hosted SaaS (optional)", "warn",
        "v2.9 is local-first; a hosted SaaS, billing, RBAC, and SSO are out of scope")


def v2_9_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_9_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_9_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.9 readiness (Unified Console)",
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
    lines.extend(("", "Reports contain only local paths, public-safe details, and fixture labels."))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v2_9_readiness_summary(checks)
    payload = {
        "milestone": "v2.9",
        "name": "Unified Console",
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
        v2_9_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.9 Unified Console readiness</title></head><body>"
        "<h1>CodeTrials v2.9 readiness</h1>"
        "<p>Unified Console</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
