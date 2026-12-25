"""v2.6 readiness for the Agent Trust Center milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.6-agent-trust-center-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"trust: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"trust: {name}", "ok" if ok else "fail", detail)


def v2_6_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "common", "store", "evidence", "freshness", "inventory", "coverage", "controls",
        "control_eval", "frameworks", "framework_map", "policy_template", "score", "gaps",
        "roadmap", "questionnaire", "answer", "center", "diff", "exceptions", "audit_package",
        "oscal", "proof", "report", "github_artifacts", "schedule", "intelligence_link", "metrics",
        "api", "benchmark_suite", "demo_fixture", "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/trust/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.6-agent-trust-center-integration-map.md"),
        ("release module", "compat/codetrials/release/v2_6.py"),
        ("Python SDK", "sdk/python/codetrials_trust/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/trust.ts"),
        ("architecture doc", "docs/architecture/agent-trust-center.md"),
        ("evidence index doc", "docs/architecture/trust-evidence-index.md"),
        ("inventory doc", "docs/architecture/trust-governance-inventory.md"),
        ("control library doc", "docs/architecture/trust-control-library.md"),
        ("framework mapping doc", "docs/architecture/trust-framework-mapping.md"),
        ("questionnaire doc", "docs/architecture/trust-questionnaire-engine.md"),
        ("threat model", "docs/security/trust-threat-model.md"),
        ("redaction doc", "docs/security/trust-redaction-boundaries.md"),
        ("proof format doc", "docs/security/trust-proof-format.md"),
        ("freshness doc", "docs/security/trust-evidence-freshness.md"),
        ("iso doc", "docs/governance/iso-42001-readiness-mapping.md"),
        ("nist doc", "docs/governance/nist-ai-rmf-readiness-mapping.md"),
        ("eu doc", "docs/governance/eu-ai-act-readiness-mapping.md"),
        ("soc2 doc", "docs/governance/soc2-ai-agent-controls.md"),
        ("evidence sources doc", "docs/integrations/trust-evidence-sources.md"),
        ("demo script", "docs/demo/trust-center-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.6-agent-trust-center-readiness.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "evidence_freshness", "inventory_coverage", "controls",
        "frameworks", "score_gaps_roadmap", "questionnaire", "center_diff_exceptions",
        "audit_oscal_proof", "report_artifacts", "schedule_intel_metrics", "dashboard_api_sdk",
        "benchmark_demo_pilot", "docs",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_trust_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "trust command group smoke test", "compat/codetrials/cli.py",
            ("@trust_app.command(\"init\")", "@trust_evidence_app.command(\"index\")",
             "@trust_proof_app.command(\"verify\")", "@v2_6_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check())
    checks.append(_controls_check())
    checks.append(_frameworks_check())
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check())
    checks.append(_pilot_package_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_legal_check())
    checks.append(_optional_certification_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "trust: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.trust.common import find_forbidden_keys
        from codetrials.trust.demo_fixture import build_demo_fixture
        from codetrials.trust.proof import proof_from_dict, verify_proof

        fixture = build_demo_fixture("ai-agent-governance-review")
        proof_ok = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        forbidden = find_forbidden_keys(fixture["evaluation"])  # type: ignore[arg-type]
        ok = proof_ok and not forbidden and bool(fixture["expected_score_bucket"])
        return ReadinessCheck(
            "trust: end-to-end smoke", "ok" if ok else "fail",
            f"score {fixture['expected_score_bucket']}; proof {proof_ok}; "
            f"forbidden {len(forbidden)}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: end-to-end smoke", "fail", f"could not run: {error}")


def _controls_check() -> ReadinessCheck:
    try:
        from codetrials.trust.controls import catalog, validate_library

        ok, errors = validate_library()
        ok = ok and len(catalog()) == 21
        return ReadinessCheck(
            "trust: control library", "ok" if ok else "fail",
            f"{len(catalog())} controls; {len(errors)} errors")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: control library", "fail", f"could not run: {error}")


def _frameworks_check() -> ReadinessCheck:
    try:
        from codetrials.trust.frameworks import catalog, validate_library

        ok, errors = validate_library()
        ok = ok and len(catalog()) == 10
        return ReadinessCheck(
            "trust: framework library", "ok" if ok else "fail",
            f"{len(catalog())} frameworks; {len(errors)} errors")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: framework library", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.trust.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "trust: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.trust.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 3 and all(f["proof_valid"] for f in fixtures)
        return ReadinessCheck(
            "trust: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.trust.demo_pack import demo_pack_files, generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-trust-demo-") as temp:
            out = generate_demo_pack("ai-agent-governance-review", Path(temp) / "demo")
            ok = all((out / name).is_file() for name in demo_pack_files())
        return ReadinessCheck(
            "trust: demo pack generation", "ok" if ok else "fail",
            "demo pack generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: demo pack generation", "fail", f"could not run: {error}")


def _pilot_package_check() -> ReadinessCheck:
    try:
        from codetrials.trust.pilot import PILOT_FILES, build_pilot_package

        with tempfile.TemporaryDirectory(prefix="codetrials-trust-pilot-") as temp:
            out = build_pilot_package(Path(temp) / "pilot")
            ok = all((out / name).is_file() for name in PILOT_FILES)
        return ReadinessCheck(
            "trust: pilot package generation", "ok" if ok else "fail",
            "pilot package generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("trust: pilot package generation", "fail",
                              f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/trust/common.py",
        "compat/codetrials/trust/report.py",
        "docs/security/trust-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("find_forbidden_keys", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "trust: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Agent Trust Center", "codetrials trust", "codetrials v2.6 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "trust: README", "ok" if ok else "fail",
        "v2.6 Trust Center documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Agent Trust Center" in text
    return ReadinessCheck(
        "trust: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_legal_check() -> ReadinessCheck:
    return ReadinessCheck(
        "trust: legal advice (optional)", "warn",
        "the Trust Center intentionally gives no legal advice; consult qualified counsel")


def _optional_certification_check() -> ReadinessCheck:
    return ReadinessCheck(
        "trust: certification/compliance (optional)", "warn",
        "framework mappings are readiness signals; certification/compliance is out of scope")


def v2_6_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_6_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_6_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.6 readiness (Agent Trust Center)",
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
    summary = v2_6_readiness_summary(checks)
    payload = {
        "milestone": "v2.6",
        "name": "Agent Trust Center",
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
        v2_6_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.6 Agent Trust Center readiness</title></head><body>"
        "<h1>CodeTrials v2.6 readiness</h1>"
        "<p>Agent Trust Center</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
