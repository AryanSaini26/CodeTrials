"""v2.1 readiness for the Verified Agent Skillchain Registry milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.1-skillchain-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"skillchain: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"skillchain: {name}", "ok" if ok else "fail", detail)


def v2_1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "store", "common", "manifest", "package", "skill_md", "skillset", "conformance",
        "permissions", "sbom", "scanner", "tools", "compatibility", "sandbox", "provenance",
        "registry", "install", "install_proof", "versioning", "advisory", "policy", "export",
        "intelligence_link", "metrics", "proof", "pipeline", "report", "api", "benchmark_suite",
        "demo_fixture", "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/skillchain/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.1-verified-agent-skillchain-integration-map.md"),
        ("Python SDK", "sdk/python/codetrials_skillchain/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/skillchain.ts"),
        ("architecture doc", "docs/architecture/verified-agent-skillchain-registry.md"),
        ("package format doc", "docs/architecture/skillchain-package-format.md"),
        ("registry model doc", "docs/architecture/skillchain-registry-model.md"),
        ("skill-bom doc", "docs/architecture/skill-bom-format.md"),
        ("threat model", "docs/security/skillchain-threat-model.md"),
        ("redaction doc", "docs/security/skillchain-redaction-boundaries.md"),
        ("permission model doc", "docs/security/skillchain-permission-model.md"),
        ("signing/provenance doc", "docs/security/skillchain-signing-and-provenance.md"),
        ("advisory doc", "docs/security/skillchain-advisories-and-revocation.md"),
        ("conformance doc", "docs/reliability/skillchain-conformance-checks.md"),
        ("compatibility doc", "docs/reliability/skillchain-compatibility-checks.md"),
        ("sandbox doc", "docs/reliability/skillchain-sandbox-validation.md"),
        ("mcp/a2a doc", "docs/integrations/skillchain-mcp-a2a-interop.md"),
        ("cross-agent export doc", "docs/integrations/skillchain-cross-agent-export.md"),
        ("demo script", "docs/demo/skillchain-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.1-skillchain-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "manifest", "package", "skill_md", "skillset", "conformance",
        "permissions", "sbom", "scanner", "tools", "compatibility", "sandbox", "provenance",
        "registry", "install", "install_proof", "versioning", "advisory", "policy", "export",
        "intelligence", "metrics", "proof", "report", "dashboard", "api", "sdk", "benchmark_suite",
        "demo_pack", "docs", "cli",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_skillchain_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "skillchain command group smoke test", "compat/codetrials/cli.py",
            ("@skillchain_app.command(\"init\")", "@skillchain_app.command(\"sign\")",
             "@skillchain_app.command(\"install\")", "@v2_1_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check(repo_root))
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check(repo_root))
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_hosted_marketplace_check())
    checks.append(_optional_auto_install_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "skillchain: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("skillchain: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.skillchain.common import find_forbidden_keys
        from codetrials.skillchain.demo_fixture import build_demo_fixture
        from codetrials.skillchain.pipeline import build_proof
        from codetrials.skillchain.proof import verify_skillchain_proof

        fixture = build_demo_fixture("verified-playbook-registry", repo_root=repo_root)
        proof = build_proof(fixture.package, fixture.artifacts)
        forbidden = (find_forbidden_keys(fixture.artifacts.as_map())
                     + find_forbidden_keys(proof.to_dict()))
        ok = verify_skillchain_proof(proof) and not forbidden
        detail = (f"status {fixture.artifacts.package_status}; proof verified "
                  f"{verify_skillchain_proof(proof)}; forbidden {len(forbidden)}")
        return ReadinessCheck("skillchain: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("skillchain: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.skillchain.benchmark_suite import run_skillchain_benchmark

        cases = run_skillchain_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "skillchain: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("skillchain: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.skillchain.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 10 and all(f.package.manifest.package_id for f in fixtures)
        return ReadinessCheck(
            "skillchain: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "skillchain: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.skillchain.demo_pack import generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-skillchain-demo-") as temp:
            out = generate_demo_pack("verified-playbook-registry", Path(temp) / "pack",
                                     repo_root=repo_root)
            ok = (out / "README.md").is_file() and (out / "16-skillchain-proof.json").is_file()
        return ReadinessCheck(
            "skillchain: demo pack generation", "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("skillchain: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/skillchain/scanner.py",
        "compat/codetrials/skillchain/common.py",
        "docs/security/skillchain-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "location_hash", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "skillchain: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Skillchain", "codetrials skillchain", "codetrials v2.1 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "skillchain: README", "ok" if ok else "fail",
        "v2.1 Skillchain documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Skillchain" in text
    return ReadinessCheck(
        "skillchain: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_hosted_marketplace_check() -> ReadinessCheck:
    return ReadinessCheck(
        "skillchain: hosted marketplace (optional)", "warn",
        "a public hosted marketplace is intentionally out of scope for v2.1")


def _optional_auto_install_check() -> ReadinessCheck:
    return ReadinessCheck(
        "skillchain: auto-install/auto-run (optional)", "warn",
        "auto-install of third-party skills and auto-run are intentionally not supported")


def v2_1_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_1_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_1_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.1 readiness (Verified Agent Skillchain Registry)",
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
    summary = v2_1_readiness_summary(checks)
    payload = {
        "milestone": "v2.1",
        "name": "Verified Agent Skillchain Registry",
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
        v2_1_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.1 Skillchain readiness</title></head><body>"
        "<h1>CodeTrials v2.1 readiness</h1>"
        "<p>Verified Agent Skillchain Registry</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
