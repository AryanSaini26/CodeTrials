"""v2.4 readiness for the Continuous Agent Red Team + Security Validation milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.4-continuous-agent-redteam-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"redteam: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"redteam: {name}", "ok" if ok else "fail", detail)


def v2_4_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "common", "store", "surface", "catalog", "suite", "runner", "evaluate", "score",
        "remediation", "policy_pack", "evidence", "proof", "report", "github_artifacts", "schedule",
        "intelligence_link", "metrics", "api", "benchmark_suite", "demo_fixture", "demo_pack",
        "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/redteam/{module}.py"))
    scenario_modules = ("base", "mcp", "github", "ci", "skillchain", "workgraph", "gateway",
                        "release")
    for module in scenario_modules:
        checks.append(_file_check(repo_root, f"scenario {module}",
                                  f"compat/codetrials/redteam/scenarios/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.4-continuous-agent-redteam-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_4.py"),
        ("Python SDK", "sdk/python/codetrials_redteam/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/redteam.ts"),
        ("architecture doc", "docs/architecture/continuous-agent-redteam.md"),
        ("surface model doc", "docs/architecture/redteam-attack-surface-model.md"),
        ("scenario runner doc", "docs/architecture/redteam-scenario-runner.md"),
        ("threat model", "docs/security/redteam-threat-model.md"),
        ("safety boundaries", "docs/security/redteam-safety-boundaries.md"),
        ("attack catalog doc", "docs/security/redteam-attack-catalog.md"),
        ("scoring doc", "docs/security/redteam-scoring-methodology.md"),
        ("evidence/proof doc", "docs/security/redteam-evidence-and-proof.md"),
        ("remediation doc", "docs/security/redteam-remediation-policy-packs.md"),
        ("github-mcp-ci doc", "docs/integrations/redteam-github-mcp-ci.md"),
        ("continuous validation doc", "docs/deployment/redteam-continuous-validation.md"),
        ("demo script", "docs/demo/redteam-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.4-continuous-agent-redteam-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "surface", "suite", "scenarios_mcp", "scenarios_github_ci",
        "scenarios_skillchain", "scenarios_workgraph", "scenarios_gateway_release", "runner",
        "evaluate_score", "remediation", "evidence_proof", "report", "schedule",
        "intelligence_metrics", "dashboard", "api_sdk", "benchmark", "demo_fixture", "demo_pilot",
        "docs", "cli",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_redteam_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "redteam command group smoke test", "compat/codetrials/cli.py",
            ("@redteam_app.command(\"init\")", "@rt_suite_app.command(\"generate\")",
             "@rt_proof_app.command(\"verify\")", "@v2_4_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check())
    checks.append(_scenarios_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check())
    checks.append(_pilot_package_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_real_attacks_check())
    checks.append(_optional_hosted_saas_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "redteam: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.common import find_forbidden_keys
        from codetrials.redteam.demo_fixture import build_demo_fixture
        from codetrials.redteam.proof import proof_from_dict, verify_proof

        fixture = build_demo_fixture("github-mcp-agent-security")
        proof_ok = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        forbidden = find_forbidden_keys(fixture["evaluation"])  # type: ignore[arg-type]
        ok = proof_ok and not forbidden and bool(fixture["expected_validation"])
        return ReadinessCheck(
            "redteam: end-to-end smoke", "ok" if ok else "fail",
            f"validation {fixture['expected_validation']}; proof {proof_ok}; "
            f"forbidden {len(forbidden)}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: end-to-end smoke", "fail", f"could not run: {error}")


def _scenarios_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.scenarios import known_scenario_types, run_scenario

        types = known_scenario_types()
        outcomes = [run_scenario(t).outcome for t in types]
        ok = len(types) >= 40 and all(o for o in outcomes)
        return ReadinessCheck(
            "redteam: scenarios", "ok" if ok else "fail",
            f"{len(types)} scenario runners produce outcomes")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: scenarios", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "redteam: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 3 and all(f["proof_valid"] for f in fixtures)
        return ReadinessCheck(
            "redteam: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.demo_pack import demo_pack_files, generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-rt-demo-") as temp:
            out = generate_demo_pack("github-mcp-agent-security", Path(temp) / "demo")
            ok = all((out / name).is_file() for name in demo_pack_files())
        return ReadinessCheck(
            "redteam: demo pack generation", "ok" if ok else "fail",
            "demo pack generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: demo pack generation", "fail", f"could not run: {error}")


def _pilot_package_check() -> ReadinessCheck:
    try:
        from codetrials.redteam.pilot import PILOT_FILES, build_pilot_package

        with tempfile.TemporaryDirectory(prefix="codetrials-rt-pilot-") as temp:
            out = build_pilot_package(Path(temp) / "pilot")
            ok = all((out / name).is_file() for name in PILOT_FILES)
        return ReadinessCheck(
            "redteam: pilot package generation", "ok" if ok else "fail",
            "pilot package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("redteam: pilot package generation", "fail",
                              f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/redteam/common.py",
        "compat/codetrials/redteam/report.py",
        "docs/security/redteam-safety-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "redteam: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Continuous Agent Red Team", "codetrials redteam", "codetrials v2.4 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "redteam: README", "ok" if ok else "fail",
        "v2.4 Red Team documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Continuous Agent Red Team" in text
    return ReadinessCheck(
        "redteam: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_real_attacks_check() -> ReadinessCheck:
    return ReadinessCheck(
        "redteam: real attacks (optional)", "warn",
        "running attacks against real/external systems is intentionally out of scope and unsafe")


def _optional_hosted_saas_check() -> ReadinessCheck:
    return ReadinessCheck(
        "redteam: hosted SaaS (optional)", "warn",
        "hosted background scheduling and SaaS are intentionally out of scope for v2.4")


def v2_4_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_4_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_4_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.4 readiness (Continuous Agent Red Team)",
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
    summary = v2_4_readiness_summary(checks)
    payload = {
        "milestone": "v2.4",
        "name": "Continuous Agent Red Team",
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
        v2_4_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.4 Continuous Agent Red Team readiness</title></head><body>"
        "<h1>CodeTrials v2.4 readiness</h1>"
        "<p>Continuous Agent Red Team</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
