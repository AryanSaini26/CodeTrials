"""v2.0 readiness for the Agentic WorkGraph Orchestrator + Verified Playbooks milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v2.0-agentic-workgraph-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"workgraph: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"workgraph: {name}", "ok" if ok else "fail", detail)


def v2_0_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    modules = (
        "reasons", "store", "common", "requirement", "impact", "graph", "compiler", "templates",
        "simulate", "routing", "guardrails", "scheduler", "execute", "monitor", "verify", "retry",
        "conflicts", "integrate", "release_gate", "incident_feedback", "cost", "evidence", "proof",
        "pipeline", "report", "github_artifacts", "playbook", "intelligence_link", "metrics", "api",
        "benchmark_suite", "demo_fixture", "demo_pack", "pilot",
    )
    for module in modules:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/workgraph/{module}.py"))

    other_files = (
        ("integration map",
         "docs/engineering/v2.0-agentic-workgraph-integration-map.md"),
        ("Python SDK", "sdk/python/codetrials_workgraph/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/workgraph.ts"),
        ("architecture doc", "docs/architecture/agentic-workgraph.md"),
        ("compiler doc", "docs/architecture/workgraph-compiler.md"),
        ("execution doc", "docs/reliability/workgraph-execution.md"),
        ("verification doc", "docs/reliability/workgraph-verification.md"),
        ("playbook doc", "docs/governance/verified-playbooks.md"),
        ("threat model", "docs/security/workgraph-threat-model.md"),
        ("redaction doc", "docs/security/workgraph-redaction-boundaries.md"),
        ("proof format doc", "docs/security/workgraph-proof-format.md"),
        ("demo script", "docs/demo/workgraph-demo-script.md"),
        ("readiness doc", "docs/engineering/v2.0-agentic-workgraph-readiness.md"),
        ("requirement fixture", "fixtures/workgraph/requirements/billing-limits.md"),
        ("security fixture", "fixtures/workgraph/requirements/security-fix.md"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in other_files)

    test_files = (
        "integration_map", "store", "requirement", "impact", "graph", "compiler", "templates",
        "simulate", "routing", "guardrails", "scheduler", "execute", "monitor", "verify", "retry",
        "conflicts", "integrate", "release_gate", "incident", "cost", "evidence", "proof",
        "report", "github_artifacts", "playbook", "intelligence", "metrics", "dashboard", "api",
        "sdk", "benchmark_suite", "demo_pack", "docs", "cli",
    )
    for name in test_files:
        checks.append(_file_check(repo_root, f"{name} tests",
                                  f"tests/test_workgraph_{name}.py"))

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "workgraph command group smoke test", "compat/codetrials/cli.py",
            ("@workgraph_app.command(\"compile\")", "@workgraph_app.command(\"run\")",
             "@wg_proof_app.command(\"verify\")", "@v2_0_app.command(\"readiness\")")),
    ))

    checks.append(_release_check(repo_root))
    checks.append(_pipeline_smoke_check(repo_root))
    checks.append(_benchmark_suite_check())
    checks.append(_demo_fixture_check())
    checks.append(_demo_pack_check(repo_root))
    checks.append(_redaction_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_live_agent_check())
    checks.append(_optional_hosted_saas_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "workgraph: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("workgraph: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.workgraph.common import find_forbidden_keys
        from codetrials.workgraph.pipeline import build_proof, compile_from_text, run_pipeline
        from codetrials.workgraph.proof import verify_workgraph_proof

        text = (repo_root / "fixtures" / "workgraph" / "requirements"
                / "billing-limits.md").read_text(encoding="utf-8")
        requirement, graph = compile_from_text(text, source="file", repo_ref_hash="readiness")
        artifacts = run_pipeline(requirement, graph, repo_root=repo_root)
        proof = build_proof(artifacts)
        forbidden = find_forbidden_keys(artifacts.as_map()) + find_forbidden_keys(proof.to_dict())
        ok = bool(graph.nodes) and verify_workgraph_proof(proof) and not forbidden
        detail = (f"{len(graph.nodes)} nodes; status {artifacts.graph_status}; proof verified "
                  f"{verify_workgraph_proof(proof)}; forbidden {len(forbidden)}")
        return ReadinessCheck("workgraph: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("workgraph: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.workgraph.benchmark_suite import run_workgraph_benchmark

        cases = run_workgraph_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "workgraph: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("workgraph: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.workgraph.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 12 and all(f.graph.workgraph_id for f in fixtures)
        return ReadinessCheck(
            "workgraph: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "workgraph: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.workgraph.demo_pack import generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-workgraph-demo-") as temp:
            out = generate_demo_pack("billing-limits-workflow", Path(temp) / "pack",
                                     repo_root=repo_root)
            ok = (out / "README.md").is_file() and (out / "15-workgraph-proof.json").is_file()
        return ReadinessCheck(
            "workgraph: demo pack generation", "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("workgraph: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/workgraph/requirement.py",
        "tests/test_workgraph_requirement.py",
        "docs/security/workgraph-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file())
    needles = ("raw_private_ref", "find_forbidden_keys", "public")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "workgraph: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}")


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("WorkGraph", "codetrials workgraph", "codetrials v2.0 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "workgraph: README", "ok" if ok else "fail",
        "v2.0 WorkGraph documented" if ok else f"missing markers: {missing}")


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "WorkGraph" in text
    return ReadinessCheck(
        "workgraph: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing")


def _optional_live_agent_check() -> ReadinessCheck:
    return ReadinessCheck(
        "workgraph: live agent execution (optional)", "warn",
        "live enforce-mode execution with real agents is intentionally confirm-gated and optional")


def _optional_hosted_saas_check() -> ReadinessCheck:
    return ReadinessCheck(
        "workgraph: hosted SaaS (optional)", "warn",
        "hosted SaaS is intentionally out of scope for v2.0")


def v2_0_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v2_0_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v2_0_readiness_summary(checks)
    lines = [
        "# CodeTrials v2.0 readiness (Agentic WorkGraph Orchestrator + Verified Playbooks)",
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
    summary = v2_0_readiness_summary(checks)
    payload = {
        "milestone": "v2.0",
        "name": "Agentic WorkGraph Orchestrator + Verified Playbooks",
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
        v2_0_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks)
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v2.0 WorkGraph readiness</title></head><body>"
        "<h1>CodeTrials v2.0 readiness</h1>"
        "<p>Agentic WorkGraph Orchestrator + Verified Playbooks</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n", encoding="utf-8")
    return directory
