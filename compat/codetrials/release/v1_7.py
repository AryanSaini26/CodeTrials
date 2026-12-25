"""v1.7 readiness for AI Change Incident Forensics and Recovery."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v1.7-ai-change-incident-forensics-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"incident: {name}",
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
    detail = f"{relative} exposes {', '.join(needles)}" if ok else (
        f"{relative} missing {', '.join(missing)}" if path.is_file() else f"{relative} missing"
    )
    return ReadinessCheck(f"incident: {name}", "ok" if ok else "fail", detail)


def v1_7_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the deterministic v1.7 readiness checklist."""
    checks: list[ReadinessCheck] = []

    required_files: tuple[tuple[str, str], ...] = (
        ("signal model", "compat/codetrials/incident/model.py"),
        ("storage layout", "compat/codetrials/incident/store.py"),
        ("ingestion adapters", "compat/codetrials/incident/adapters.py"),
        ("release linkage", "compat/codetrials/incident/linkage.py"),
        ("timeline builder", "compat/codetrials/incident/timeline.py"),
        ("causal graph", "compat/codetrials/incident/causal_graph.py"),
        ("AI-change attribution", "compat/codetrials/incident/attribution.py"),
        ("failure classifier", "compat/codetrials/incident/failure.py"),
        ("impact model", "compat/codetrials/incident/impact.py"),
        ("recovery planner", "compat/codetrials/incident/recovery.py"),
        ("recovery verification", "compat/codetrials/incident/recovery_verification.py"),
        ("postmortem generation", "compat/codetrials/incident/postmortem.py"),
        ("follow-up generator", "compat/codetrials/incident/followups.py"),
        ("policy update planner", "compat/codetrials/incident/policy_update.py"),
        ("incident proof", "compat/codetrials/incident/proof.py"),
        ("evidence bundle", "compat/codetrials/incident/evidence_bundle.py"),
        ("incident report", "compat/codetrials/incident/report.py"),
        ("GitHub artifacts", "compat/codetrials/incident/github_artifacts.py"),
        ("provider fixtures", "compat/codetrials/incident/providers.py"),
        ("observability correlation", "compat/codetrials/incident/observability.py"),
        ("runbook scaffold", "compat/codetrials/incident/runbook.py"),
        ("intelligence integration", "compat/codetrials/incident/intelligence.py"),
        ("metrics", "compat/codetrials/incident/metrics.py"),
        ("API", "compat/codetrials/incident/api.py"),
        ("benchmark", "compat/codetrials/incident/benchmark.py"),
        ("demo fixture generator", "compat/codetrials/incident/demo_fixture.py"),
        ("demo pack generator", "compat/codetrials/incident/demo_pack.py"),
        ("Python SDK", "sdk/python/codetrials_incident/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/incident.ts"),
        ("architecture doc", "docs/architecture/ai-change-incident-forensics.md"),
        ("timeline doc", "docs/reliability/incident-timeline-format.md"),
        ("causal graph doc", "docs/architecture/incident-causal-evidence-graph.md"),
        ("attribution doc", "docs/reliability/ai-change-attribution-model.md"),
        ("recovery doc", "docs/reliability/recovery-plan-format.md"),
        ("recovery verification doc", "docs/reliability/recovery-verification.md"),
        ("proof doc", "docs/security/incident-proof-format.md"),
        ("redaction doc", "docs/security/incident-redaction-boundaries.md"),
        ("provider docs", "docs/integrations/incident-provider-fixtures.md"),
        ("demo script", "docs/demo/incident-forensics-demo-script.md"),
        (
            "integration map",
            "docs/engineering/v1.7-ai-change-incident-forensics-integration-map.md",
        ),
        ("readiness doc", "docs/engineering/v1.7-ai-change-incident-forensics-readiness.md"),
        ("threat model", "docs/security/incident-forensics-threat-model.md"),
        ("README incident docs", "README.md"),
        (
            "payment incident fixture",
            "fixtures/incidents/payment-error-spike-after-ai-release.json",
        ),
        ("matching release fixture", "fixtures/releases/incident-matching-release.json"),
        ("release history fixture", "fixtures/releases/incident-release-history.json"),
    )
    checks.extend(_file_check(repo_root, name, relative) for name, relative in required_files)

    test_files: tuple[tuple[str, str], ...] = (
        ("signal model tests", "tests/test_incident_signal.py"),
        ("ingestion adapter tests", "tests/test_incident_adapters.py"),
        ("release linkage tests", "tests/test_incident_linkage.py"),
        ("timeline builder tests", "tests/test_incident_timeline.py"),
        ("causal graph tests", "tests/test_incident_causal_graph.py"),
        ("AI-change attribution tests", "tests/test_incident_attribution.py"),
        ("failure classifier tests", "tests/test_incident_failure.py"),
        ("impact model tests", "tests/test_incident_impact.py"),
        ("recovery planner tests", "tests/test_incident_recovery.py"),
        ("recovery verification tests", "tests/test_incident_recovery_verification.py"),
        ("postmortem generation tests", "tests/test_incident_postmortem.py"),
        ("follow-up generator tests", "tests/test_incident_followups.py"),
        ("policy update planner tests", "tests/test_incident_policy_update.py"),
        ("incident proof tests", "tests/test_incident_proof.py"),
        ("incident evidence bundle tests", "tests/test_incident_evidence_bundle.py"),
        ("incident report tests", "tests/test_incident_report.py"),
        ("GitHub comment/check snapshot tests", "tests/test_incident_github_artifacts.py"),
        ("provider fixture tests", "tests/test_incident_providers.py"),
        ("observability correlation tests", "tests/test_incident_observability.py"),
        ("runbook scaffold tests", "tests/test_incident_runbook.py"),
        ("intelligence integration tests", "tests/test_incident_intelligence.py"),
        ("metrics tests", "tests/test_incident_metrics.py"),
        ("dashboard route tests", "tests/test_incident_dashboard.py"),
        ("API tests", "tests/test_incident_api.py"),
        ("SDK tests", "tests/test_incident_sdk.py"),
        ("benchmark smoke tests", "tests/test_incident_benchmark.py"),
        ("demo fixture generation tests", "tests/test_incident_demo_fixture.py"),
        ("demo pack generation tests", "tests/test_incident_demo_pack.py"),
        ("docs existence checks", "tests/test_incident_docs.py"),
        ("integration map tests", "tests/test_incident_integration_map.py"),
    )
    checks.extend(_file_check(repo_root, name, relative) for name, relative in test_files)

    checks.extend(
        (
            _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
            _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
            _contains_check(
                repo_root,
                "pytest check",
                "pyproject.toml",
                ("[tool.pytest.ini_options]",),
            ),
            _contains_check(
                repo_root,
                "incident command group smoke test",
                "compat/codetrials/cli.py",
                ("incident_app = typer.Typer", "@incident_app.command(\"status\")",
                 "@incident_app.command(\"timeline\")", "@incident_app.command(\"report\")"),
            ),
        )
    )

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check(repo_root))
    checks.append(_benchmark_smoke_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check())
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_live_provider_check())
    checks.append(_optional_production_observability_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "incident: release check",
            "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("incident: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.incident import (
            build_attribution,
            build_causal_graph,
            build_incident_impact,
            build_recovery_plan,
            build_timeline,
            classify_incident_failure,
            link_release_file,
            load_incident_signal_file,
            verify_recovery,
        )

        signal = load_incident_signal_file(
            repo_root / "fixtures" / "incidents" / "payment-error-spike-after-ai-release.json"
        )
        linkage = link_release_file(
            signal,
            repo_root / "fixtures" / "releases" / "incident-matching-release.json",
        )
        timeline = build_timeline(signal, linked_release=linkage)
        graph = build_causal_graph(signal, linkage=linkage, timeline=timeline)
        attribution = build_attribution(signal, linkage)
        failure = classify_incident_failure(signal, linkage=linkage, attribution=attribution)
        impact = build_incident_impact(signal, classification=failure)
        plan = build_recovery_plan(
            signal,
            linkage=linkage,
            classification=failure,
            impact=impact,
            attribution=attribution,
        )
        recovery = verify_recovery(
            signal,
            plan=plan,
            linkage=linkage,
            classification=failure,
            impact=impact,
        )
        ok = bool(timeline.events) and bool(graph.nodes) and attribution.classification != ""
        detail = (
            f"{linkage.status}; {len(timeline.events)} events; {len(graph.nodes)} graph nodes; "
            f"{failure.primary_category}; {recovery.status}"
        )
        return ReadinessCheck("incident: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("incident: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_smoke_check() -> ReadinessCheck:
    try:
        from codetrials.incident.benchmark import run_incident_benchmark

        cases = run_incident_benchmark("all")
        ok = bool(cases) and all(case.matched for case in cases)
        return ReadinessCheck(
            "incident: benchmark smoke",
            "ok" if ok else "fail",
            f"{len(cases)} fixture scenarios matched expected classes",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("incident: benchmark smoke", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.incident.demo_fixture import build_demo_fixture

        fixture = build_demo_fixture("ai-payment-regression")
        ok = (
            fixture.incident.incident_id.startswith("ctinc_")
            and fixture.expected_attribution.get("classification")
            in {"likely", "possible", "confirmed_by_fixture"}
        )
        return ReadinessCheck(
            "incident: demo fixture generation",
            "ok" if ok else "fail",
            f"{fixture.scenario} -> {fixture.expected_attribution.get('classification')}",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "incident: demo fixture generation",
            "fail",
            f"could not run: {error}",
        )


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.incident.demo_pack import generate_incident_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-incident-demo-pack-") as temp:
            out = generate_incident_demo_pack(
                "ai-payment-regression-incident",
                Path(temp) / "pack",
            )
            ok = (out / "README.md").is_file() and (out / "13-incident-proof.json").is_file()
        return ReadinessCheck(
            "incident: demo pack generation",
            "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("incident: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/incident/model.py",
        "compat/codetrials/incident/report.py",
        "compat/codetrials/incident/proof.py",
        "tests/test_incident_signal.py",
        "tests/test_incident_report.py",
        "tests/test_incident_demo_pack.py",
        "docs/security/incident-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / relative).read_text(encoding="utf-8", errors="ignore")
        for relative in paths
        if (repo_root / relative).is_file()
    )
    needles = ("raw_private_ref", "public-safe", "AKIA")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "incident: redaction tests",
        "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}",
    )


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "AI Change Incident Forensics and Recovery" in text
    return ReadinessCheck(
        "incident: changelog",
        "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    )


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = (
        "AI Change Incident Forensics and Recovery",
        "codetrials incident ingest",
        "codetrials v1.7 readiness",
    )
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "incident: README",
        "ok" if ok else "fail",
        "v1.7 incident forensics documented" if ok else f"missing markers: {missing}",
    )


def _optional_live_provider_check() -> ReadinessCheck:
    return ReadinessCheck(
        "incident: live provider credentials (optional)",
        "warn",
        "optional live incident-provider credentials are intentionally not required for v1.7",
    )


def _optional_production_observability_check() -> ReadinessCheck:
    return ReadinessCheck(
        "incident: production observability access (optional)",
        "warn",
        "optional production observability API access is intentionally fixture-first in v1.7",
    )


def v1_7_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v1_7_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_7_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.7 readiness (AI Change Incident Forensics and Recovery)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |"
        )
    lines.extend(("", "Reports contain only local paths, public-safe details, and fixture labels."))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v1_7_readiness_summary(checks)
    payload = {
        "milestone": "v1.7",
        "name": "AI Change Incident Forensics and Recovery",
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
    }
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (directory / f"{REPORT_STEM}.md").write_text(
        v1_7_readiness_markdown(checks),
        encoding="utf-8",
    )
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td>"
        f"<td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks
    )
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v1.7 incident readiness</title></head><body>"
        "<h1>CodeTrials v1.7 readiness</h1>"
        "<p>AI Change Incident Forensics and Recovery</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n",
        encoding="utf-8",
    )
    return directory
