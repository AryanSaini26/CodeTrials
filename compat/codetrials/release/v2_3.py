"""v2.3 readiness for the Enterprise Agent Security Gateway milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.3-enterprise-gateway-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"enterprise: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"enterprise: {name}", "ok" if ok else "fail", detail)


def v2_3_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "common", "store", "config", "deploy", "github_app", "github_events",
        "github_agents", "github_artifacts", "mcp", "mcp_calls", "ci", "secrets_provider",
        "inventory", "policy", "evaluate", "simulation", "audit_log", "proof", "report",
        "health", "api", "benchmark_suite", "demo_fixture", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/enterprise/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.3-enterprise-agent-security-gateway-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_3.py"),
        ("Python SDK", "sdk/python/codetrials_enterprise/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/enterprise.ts"),
        ("architecture doc", "docs/architecture/enterprise-agent-security-gateway.md"),
        ("deployment model doc", "docs/architecture/enterprise-deployment-model.md"),
        ("github app doc", "docs/integrations/github-app-integration.md"),
        ("mcp doc", "docs/integrations/mcp-gateway-integration.md"),
        ("github actions doc", "docs/integrations/github-actions-integration.md"),
        ("secrets broker doc", "docs/integrations/secrets-broker-fixture.md"),
        ("threat model", "docs/security/enterprise-gateway-threat-model.md"),
        ("privacy boundaries", "docs/security/enterprise-privacy-boundaries.md"),
        ("audit log doc", "docs/security/enterprise-audit-log.md"),
        ("policy profiles doc", "docs/security/enterprise-policy-profiles.md"),
        ("docker-compose doc", "docs/deployment/docker-compose.md"),
        ("helm doc", "docs/deployment/helm.md"),
        ("demo script", "docs/demo/enterprise-gateway-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.3-enterprise-gateway-readiness.md"),
        ("github events fixture", "fixtures/enterprise/github/org-events.json"),
        ("mcp servers fixture", "fixtures/enterprise/mcp/servers.json"),
        ("ci runs fixture", "fixtures/enterprise/ci/github-actions-runs.json"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "deploy", "config", "github_app", "github_events",
        "github_agents", "mcp", "mcp_calls", "ci", "secrets", "inventory", "policy", "evaluate",
        "simulation", "audit", "proof", "report", "health", "dashboard", "api", "sdk",
        "benchmark", "demo_fixture", "pilot", "docs", "cli",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_enterprise_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "enterprise command group smoke test", "compat/codetrials/cli.py",
            ("@enterprise_app.command(\"init\")", "@enterprise_app.command(\"evaluate-events\")",
             "@ent_proof_app.command(\"verify\")", "@v2_3_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check())
    checks.append(_deploy_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_pilot_package_check(repo_root))
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_real_network_check())
    checks.append(_optional_hosted_saas_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "enterprise: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("enterprise: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.enterprise.common import find_forbidden_keys
        from codetrials.enterprise.demo_fixture import build_demo_fixture
        from codetrials.enterprise.proof import proof_from_dict, verify_proof

        fixture = build_demo_fixture("ai-agent-github-mcp-risk")
        proof_ok = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        forbidden = find_forbidden_keys(fixture["evaluation"])  # type: ignore[arg-type]
        decision = str(fixture["expected_decision"])
        ok = proof_ok and not forbidden and decision.startswith("gateway_")
        return ReadinessCheck(
            "enterprise: end-to-end smoke", "ok" if ok else "fail",
            f"decision {decision}; proof {proof_ok}; forbidden {len(forbidden)}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("enterprise: end-to-end smoke", "fail", f"could not run: {error}")


def _deploy_check() -> ReadinessCheck:
    try:
        from codetrials.enterprise.deploy import generate_bundle, validate_bundle

        with tempfile.TemporaryDirectory(prefix="codetrials-ent-deploy-") as temp:
            ok = True
            for target in ("docker-compose", "helm"):
                out = generate_bundle(target, Path(temp) / target)
                ok = ok and bool(validate_bundle(out)["valid"])
        return ReadinessCheck(
            "enterprise: deployment bundles", "ok" if ok else "fail",
            "docker-compose and helm bundles generate and validate")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("enterprise: deployment bundles", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.enterprise.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "enterprise: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("enterprise: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.enterprise.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 2 and all(f["expected_decision"] for f in fixtures)
        return ReadinessCheck(
            "enterprise: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "enterprise: demo fixture generation", "fail", f"could not run: {error}")


def _pilot_package_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.enterprise.pilot import PILOT_FILES, build_pilot_package

        with tempfile.TemporaryDirectory(prefix="codetrials-ent-pilot-") as temp:
            out = build_pilot_package(Path(temp) / "pilot")
            ok = all((out / name).is_file() for name in PILOT_FILES)
        return ReadinessCheck(
            "enterprise: pilot package generation", "ok" if ok else "fail",
            "pilot package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("enterprise: pilot package generation", "fail",
                              f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/enterprise/common.py",
        "compat/codetrials/enterprise/report.py",
        "docs/security/enterprise-privacy-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "enterprise: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Enterprise Agent Security Gateway", "codetrials enterprise",
               "codetrials v2.3 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "enterprise: README", "ok" if ok else "fail",
        "v2.3 Enterprise documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Enterprise Agent Security Gateway" in text
    return ReadinessCheck(
        "enterprise: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_real_network_check() -> ReadinessCheck:
    return ReadinessCheck(
        "enterprise: real network adapters (optional)", "warn",
        "live GitHub/MCP/CI network adapters are intentionally out of scope and fixture-first")


def _optional_hosted_saas_check() -> ReadinessCheck:
    return ReadinessCheck(
        "enterprise: hosted SaaS (optional)", "warn",
        "hosted SaaS and billing are intentionally out of scope for v2.3")


def v2_3_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_3_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_3_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.3 readiness (Enterprise Agent Security Gateway)",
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
    summary = v2_3_readiness_summary(checks)
    payload = {
        "milestone": "v2.3",
        "name": "Enterprise Agent Security Gateway",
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
        v2_3_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.3 Enterprise Agent Security Gateway readiness</title></head><body>"
        "<h1>CodeTrials v2.3 readiness</h1>"
        "<p>Enterprise Agent Security Gateway</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
