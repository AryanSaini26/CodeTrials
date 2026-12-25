"""v2.5 readiness for the Agent Detection & Response milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.5-agent-detection-response-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"adr: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"adr: {name}", "ok" if ok else "fail", detail)


def v2_5_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "common", "store", "ingest", "telemetry", "sessions", "detections", "packs",
        "engine", "baseline", "correlate", "incidents", "score", "investigate", "response",
        "respond", "export", "feedback", "evidence", "proof", "report", "github_artifacts",
        "schedule", "intelligence_link", "metrics", "api", "benchmark_suite", "demo_fixture",
        "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/adr/{module}.py"))
    detector_modules = ("base", "agent", "mcp", "credential", "github", "skillchain")
    for module in detector_modules:
        checks.append(_file_check(repo_root, f"detector {module}",
                                  f"compat/codetrials/adr/detectors/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.5-agent-detection-response-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_5.py"),
        ("Python SDK", "sdk/python/codetrials_adr/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/adr.ts"),
        ("architecture doc", "docs/architecture/agent-detection-response.md"),
        ("telemetry model doc", "docs/architecture/adr-telemetry-model.md"),
        ("session model doc", "docs/architecture/adr-session-model.md"),
        ("detection engine doc", "docs/architecture/adr-detection-engine.md"),
        ("correlation doc", "docs/architecture/adr-correlation-graph.md"),
        ("threat model", "docs/security/adr-threat-model.md"),
        ("detection catalog doc", "docs/security/adr-detection-catalog.md"),
        ("response actions doc", "docs/security/adr-response-actions.md"),
        ("evidence/proof doc", "docs/security/adr-evidence-and-proof.md"),
        ("github-mcp-ci doc", "docs/integrations/adr-github-mcp-ci.md"),
        ("soc-siem doc", "docs/integrations/adr-soc-siem-exports.md"),
        ("continuous monitoring doc", "docs/deployment/adr-continuous-monitoring.md"),
        ("demo script", "docs/demo/adr-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.5-agent-detection-response-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "telemetry", "sessions", "detections",
        "baseline_correlate", "incidents_score", "investigate_respond", "export_feedback",
        "evidence_proof_report", "artifacts_schedule_intel_metrics", "dashboard_api_sdk",
        "benchmark_demo_pilot", "docs",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_adr_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "adr command group smoke test", "compat/codetrials/cli.py",
            ("@adr_app.command(\"init\")", "@adr_sessions_app.command(\"build\")",
             "@adr_proof_app.command(\"verify\")", "@v2_5_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check())
    checks.append(_detections_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check())
    checks.append(_pilot_package_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_realtime_check())
    checks.append(_optional_hosted_saas_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "adr: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.adr.common import find_forbidden_keys
        from codetrials.adr.demo_fixture import build_demo_fixture
        from codetrials.adr.proof import proof_from_dict, verify_proof

        fixture = build_demo_fixture("risky-agent-session")
        proof_ok = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        forbidden = find_forbidden_keys(fixture["incidents"])  # type: ignore[arg-type]
        ok = proof_ok and not forbidden and bool(fixture["expected_incident_category"])
        return ReadinessCheck(
            "adr: end-to-end smoke", "ok" if ok else "fail",
            f"incident {fixture['expected_incident_category']}; proof {proof_ok}; "
            f"forbidden {len(forbidden)}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: end-to-end smoke", "fail", f"could not run: {error}")


def _detections_check() -> ReadinessCheck:
    try:
        from codetrials.adr.detections import catalog, validate_catalog

        ok, errors = validate_catalog()
        ok = ok and len(catalog()) >= 40
        return ReadinessCheck(
            "adr: detection catalog", "ok" if ok else "fail",
            f"{len(catalog())} detections; {len(errors)} errors")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: detection catalog", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.adr.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "adr: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.adr.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 3 and all(f["proof_valid"] for f in fixtures)
        return ReadinessCheck(
            "adr: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.adr.demo_pack import demo_pack_files, generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-adr-demo-") as temp:
            out = generate_demo_pack("risky-agent-session", Path(temp) / "demo")
            ok = all((out / name).is_file() for name in demo_pack_files())
        return ReadinessCheck(
            "adr: demo pack generation", "ok" if ok else "fail",
            "demo pack generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: demo pack generation", "fail", f"could not run: {error}")


def _pilot_package_check() -> ReadinessCheck:
    try:
        from codetrials.adr.pilot import PILOT_FILES, build_pilot_package

        with tempfile.TemporaryDirectory(prefix="codetrials-adr-pilot-") as temp:
            out = build_pilot_package(Path(temp) / "pilot")
            ok = all((out / name).is_file() for name in PILOT_FILES)
        return ReadinessCheck(
            "adr: pilot package generation", "ok" if ok else "fail",
            "pilot package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("adr: pilot package generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/adr/common.py",
        "compat/codetrials/adr/report.py",
        "docs/security/adr-threat-model.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "adr: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Agent Detection & Response", "codetrials adr", "codetrials v2.5 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "adr: README", "ok" if ok else "fail",
        "v2.5 ADR documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Agent Detection & Response" in text
    return ReadinessCheck(
        "adr: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_realtime_check() -> ReadinessCheck:
    return ReadinessCheck(
        "adr: real-time production monitoring (optional)", "warn",
        "always-on real-time production monitoring is intentionally out of scope for v2.5")


def _optional_hosted_saas_check() -> ReadinessCheck:
    return ReadinessCheck(
        "adr: hosted SaaS (optional)", "warn",
        "hosted background scheduling and SaaS are intentionally out of scope for v2.5")


def v2_5_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_5_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_5_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.5 readiness (Agent Detection & Response)",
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
    summary = v2_5_readiness_summary(checks)
    payload = {
        "milestone": "v2.5",
        "name": "Agent Detection & Response",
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
        v2_5_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.5 Agent Detection &amp; Response readiness</title></head><body>"
        "<h1>CodeTrials v2.5 readiness</h1>"
        "<p>Agent Detection &amp; Response</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
