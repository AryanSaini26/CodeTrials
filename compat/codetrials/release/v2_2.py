"""v2.2 readiness for the Agent Access Gateway milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.2-agent-access-gateway-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"gateway: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"gateway: {name}", "ok" if ok else "fail", detail)


def v2_2_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "store", "common", "agents", "tools", "discovery", "attestation", "permissions",
        "context", "dlp", "credentials", "call", "policy", "dataflow", "proxy", "approvals",
        "enforcement", "sessions", "metadata_risk", "incident_link", "evidence", "proof",
        "pipeline", "report", "github_artifacts", "intelligence_link", "metrics", "api",
        "benchmark_suite",
        "demo_fixture", "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/gateway/{module}.py"))

    other_files = (
        ("integration map", "docs/engineering/v2.2-agent-access-gateway-integration-map.md"),
        ("Python SDK", "sdk/python/codetrials_gateway/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/gateway.ts"),
        ("architecture doc", "docs/architecture/agent-access-gateway.md"),
        ("policy engine doc", "docs/architecture/gateway-policy-engine.md"),
        ("credential broker doc", "docs/architecture/gateway-credential-broker.md"),
        ("dataflow doc", "docs/architecture/gateway-dataflow-control.md"),
        ("mcp proxy doc", "docs/architecture/mcp-tool-proxy.md"),
        ("threat model", "docs/security/gateway-threat-model.md"),
        ("redaction doc", "docs/security/gateway-redaction-boundaries.md"),
        ("permission model doc", "docs/security/gateway-permission-model.md"),
        ("attestation doc", "docs/security/gateway-capability-attestation.md"),
        ("kill switch doc", "docs/security/gateway-kill-switch-and-quarantine.md"),
        ("fixture proxy doc", "docs/reliability/gateway-fixture-proxy.md"),
        ("evidence doc", "docs/reliability/gateway-evidence-and-proof.md"),
        ("mcp integration doc", "docs/integrations/gateway-mcp-integration.md"),
        ("github artifacts doc", "docs/integrations/gateway-github-artifacts.md"),
        ("demo script", "docs/demo/gateway-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.2-agent-access-gateway-readiness.md"),
        ("github tool fixture", "fixtures/gateway/tools/github-mcp.json"),
        ("secret call fixture", "fixtures/gateway/calls/secret-to-network.json"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "agents", "tools", "discovery", "attestation", "permissions",
        "context", "dlp", "credentials", "call", "policy", "dataflow", "proxy", "approvals",
        "enforcement", "sessions", "metadata_risk", "incident", "evidence", "proof", "report",
        "github_artifacts", "intelligence", "metrics", "dashboard", "api", "sdk", "benchmark_suite",
        "demo_pack", "docs", "cli",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_gateway_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "gateway command group smoke test", "compat/codetrials/cli.py",
            ("@gateway_app.command(\"init\")", "@gw_call_app.command(\"evaluate\")",
             "@gw_proof_app.command(\"verify\")", "@v2_2_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check(repo_root))
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check(repo_root))
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_real_proxy_check())
    checks.append(_optional_hosted_saas_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "gateway: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("gateway: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.gateway.common import find_forbidden_keys
        from codetrials.gateway.demo_fixture import build_demo_fixture
        from codetrials.gateway.pipeline import build_proof
        from codetrials.gateway.proof import verify_gateway_proof

        fixture = build_demo_fixture("blocked-secret-exfiltration")
        proof = build_proof(fixture.artifacts)
        forbidden = (find_forbidden_keys(fixture.artifacts.as_map())
                     + find_forbidden_keys(proof.to_dict()))
        ok = (fixture.artifacts.decision == "gateway_dataflow_blocked"
              and verify_gateway_proof(proof) and not forbidden)
        detail = (f"decision {fixture.artifacts.decision}; proof verified "
                  f"{verify_gateway_proof(proof)}; forbidden {len(forbidden)}")
        return ReadinessCheck("gateway: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("gateway: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.gateway.benchmark_suite import run_gateway_benchmark

        cases = run_gateway_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "gateway: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("gateway: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.gateway.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 10 and all(f.artifacts.decision for f in fixtures)
        return ReadinessCheck(
            "gateway: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "gateway: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.gateway.demo_pack import generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-gateway-demo-") as temp:
            out = generate_demo_pack("blocked-secret-exfiltration", Path(temp) / "pack",
                                     repo_root=repo_root)
            ok = (out / "README.md").is_file() and (out / "17-gateway-proof.json").is_file()
        return ReadinessCheck(
            "gateway: demo pack generation", "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("gateway: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/gateway/dlp.py",
        "compat/codetrials/gateway/common.py",
        "docs/security/gateway-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "redact", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "gateway: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Agent Access Gateway", "codetrials gateway", "codetrials v2.2 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "gateway: README", "ok" if ok else "fail",
        "v2.2 Gateway documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Agent Access Gateway" in text
    return ReadinessCheck(
        "gateway: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_real_proxy_check() -> ReadinessCheck:
    return ReadinessCheck(
        "gateway: real proxy mode (optional)", "warn",
        "a real (non-fixture) MCP/tool proxy is intentionally out of scope and confirm-gated")


def _optional_hosted_saas_check() -> ReadinessCheck:
    return ReadinessCheck(
        "gateway: hosted SaaS (optional)", "warn",
        "hosted SaaS is intentionally out of scope for v2.2")


def v2_2_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_2_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_2_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.2 readiness (Agent Access Gateway)",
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
    summary = v2_2_readiness_summary(checks)
    payload = {
        "milestone": "v2.2",
        "name": "Agent Access Gateway",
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
        v2_2_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.2 Agent Access Gateway readiness</title></head><body>"
        "<h1>CodeTrials v2.2 readiness</h1>"
        "<p>Agent Access Gateway</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
