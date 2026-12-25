"""v2.8 readiness for the Agent Telemetry Sensor Runtime milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.8-agent-telemetry-sensor-runtime-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"sensor: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"sensor: {name}", "ok" if ok else "fail", detail)


def v2_8_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "common", "reasons", "store", "schema", "privacy", "github", "mcp", "ci", "local_agent",
        "normalize", "event_store", "export", "replay", "feeds", "metrics", "reliability",
        "migration", "proof", "report", "github_artifacts", "schedule", "intelligence_link",
        "api", "benchmark_suite", "demo_fixture", "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/sensor/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.8-agent-telemetry-sensor-runtime-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_8.py"),
        ("Python SDK", "sdk/python/codetrials_sensor/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/sensor.ts"),
        ("architecture doc", "docs/architecture/agent-telemetry-sensor-runtime.md"),
        ("schema doc", "docs/architecture/sensor-telemetry-schema.md"),
        ("event store doc", "docs/architecture/sensor-event-store.md"),
        ("replay lab doc", "docs/architecture/sensor-replay-lab.md"),
        ("threat model", "docs/security/sensor-threat-model.md"),
        ("privacy boundaries doc", "docs/security/sensor-privacy-boundaries.md"),
        ("proof format doc", "docs/security/sensor-proof-format.md"),
        ("github webhooks doc", "docs/integrations/sensor-github-webhooks.md"),
        ("mcp doc", "docs/integrations/sensor-mcp.md"),
        ("ci doc", "docs/integrations/sensor-ci.md"),
        ("local agent doc", "docs/integrations/sensor-local-agent-wrapper.md"),
        ("otel export doc", "docs/integrations/sensor-otel-export.md"),
        ("demo script", "docs/demo/sensor-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.8-agent-telemetry-sensor-runtime-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "cli", "schema_privacy", "github", "mcp", "ci_local_agent",
        "normalize_store", "export", "replay", "feeds", "metrics_reliability_migration",
        "proof_report", "artifacts_schedule", "intelligence", "dashboard_api_sdk",
        "benchmark_demo_pilot",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_sensor_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "sensor command group smoke test", "compat/codetrials/cli.py",
            ("@sensor_app.command(\"init\")", "@sensor_schema_app.command(\"export\")",
             "@sensor_proof_app.command(\"verify\")", "@v2_8_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check())
    checks.append(_schema_check())
    checks.append(_privacy_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check())
    checks.append(_pilot_package_check())
    checks.append(_reliability_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_observe_check())
    checks.append(_optional_hosted_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "sensor: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.common import find_forbidden_keys
        from codetrials.sensor.demo_fixture import build_demo_fixture
        from codetrials.sensor.proof import proof_from_dict, verify_proof

        fixture = build_demo_fixture("github-mcp-ci-agent-trace")
        proof_ok = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        forbidden = find_forbidden_keys(fixture["events"])  # type: ignore[arg-type]
        ok = proof_ok and not forbidden and bool(fixture["event_store_valid"])
        return ReadinessCheck(
            "sensor: end-to-end smoke", "ok" if ok else "fail",
            f"events {fixture['expected_event_count']}; proof {proof_ok}; "
            f"forbidden {len(forbidden)}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: end-to-end smoke", "fail", f"could not run: {error}")


def _schema_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.schema import export_schema, validate_schema

        ok, errors = validate_schema(export_schema())
        return ReadinessCheck(
            "sensor: telemetry schema", "ok" if ok else "fail",
            "schema valid" if ok else f"{len(errors)} errors")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: telemetry schema", "fail", f"could not run: {error}")


def _privacy_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.privacy import check_privacy, default_policy

        result = check_privacy([{"source_system": "mcp", "prompt": "x"}], default_policy())
        ok = result["rejected_count"] == 1
        return ReadinessCheck(
            "sensor: privacy engine", "ok" if ok else "fail",
            "forbidden content rejected" if ok else "privacy engine did not reject")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: privacy engine", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "sensor: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 3 and all(f["proof_valid"] for f in fixtures)
        return ReadinessCheck(
            "sensor: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.demo_pack import demo_pack_files, generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-sensor-demo-") as temp:
            out = generate_demo_pack("github-mcp-ci-agent-trace", Path(temp) / "demo")
            ok = all((out / name).is_file() for name in demo_pack_files())
        return ReadinessCheck(
            "sensor: demo pack generation", "ok" if ok else "fail",
            "demo pack generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: demo pack generation", "fail", f"could not run: {error}")


def _pilot_package_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.pilot import PILOT_FILES, build_pilot_package

        with tempfile.TemporaryDirectory(prefix="codetrials-sensor-pilot-") as temp:
            out = build_pilot_package(Path(temp) / "pilot")
            ok = all((out / name).is_file() for name in PILOT_FILES)
        return ReadinessCheck(
            "sensor: pilot package generation", "ok" if ok else "fail",
            "pilot package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: pilot package generation", "fail",
                              f"could not run: {error}")


def _reliability_check() -> ReadinessCheck:
    try:
        from codetrials.sensor.reliability import reliability_check

        result = reliability_check(sample=100)
        ok = result["passed"] == result["total"]
        return ReadinessCheck(
            "sensor: reliability checks", "ok" if ok else "fail",
            f"{result['passed']}/{result['total']} reliability checks passed")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("sensor: reliability checks", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/sensor/common.py",
        "compat/codetrials/sensor/privacy.py",
        "docs/security/sensor-privacy-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "source-free")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "sensor: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Agent Telemetry Sensor Runtime", "codetrials sensor",
               "codetrials v2.8 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "sensor: README", "ok" if ok else "fail",
        "v2.8 Sensor Runtime documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Agent Telemetry Sensor Runtime" in text
    return ReadinessCheck(
        "sensor: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_observe_check() -> ReadinessCheck:
    return ReadinessCheck(
        "sensor: observe-first (optional)", "warn",
        "the sensor is observe-first; it never auto-blocks, kills, or quarantines real actions")


def _optional_hosted_check() -> ReadinessCheck:
    return ReadinessCheck(
        "sensor: hosted SaaS (optional)", "warn",
        "v2.8 is local-first; a hosted SaaS and unified console are intentionally out of scope")


def v2_8_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_8_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_8_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.8 readiness (Agent Telemetry Sensor Runtime)",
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
    summary = v2_8_readiness_summary(checks)
    payload = {
        "milestone": "v2.8",
        "name": "Agent Telemetry Sensor Runtime",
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
        v2_8_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.8 Agent Telemetry Sensor Runtime readiness</title></head><body>"
        "<h1>CodeTrials v2.8 readiness</h1>"
        "<p>Agent Telemetry Sensor Runtime</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
