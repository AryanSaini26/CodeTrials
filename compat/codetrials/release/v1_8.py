"""v1.8 readiness for the AgentOps Control Plane milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v1.8-agentops-control-plane-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"agentops: {name}",
        "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing",
    )


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...]
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} exposes {', '.join(needles)}" if ok
        else (f"{relative} missing {', '.join(missing)}" if path.is_file()
              else f"{relative} missing")
    )
    return ReadinessCheck(f"agentops: {name}", "ok" if ok else "fail", detail)


def v1_8_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the deterministic v1.8 readiness checklist."""
    checks: list[ReadinessCheck] = []

    required_files: tuple[tuple[str, str], ...] = (
        ("integration map",
         "docs/engineering/v1.8-agentops-control-plane-integration-map.md"),
        ("reasons", "compat/codetrials/agentops/reasons.py"),
        ("storage", "compat/codetrials/agentops/store.py"),
        ("task model", "compat/codetrials/agentops/task.py"),
        ("classifier", "compat/codetrials/agentops/classify.py"),
        ("mining", "compat/codetrials/agentops/mine.py"),
        ("agent registry", "compat/codetrials/agentops/agents.py"),
        ("benchmark", "compat/codetrials/agentops/benchmark.py"),
        ("normalizer", "compat/codetrials/agentops/normalize.py"),
        ("trust model", "compat/codetrials/agentops/trust.py"),
        ("routing policy", "compat/codetrials/agentops/routing_policy.py"),
        ("router", "compat/codetrials/agentops/router.py"),
        ("guardrails", "compat/codetrials/agentops/guardrails.py"),
        ("shadow", "compat/codetrials/agentops/shadow.py"),
        ("traces", "compat/codetrials/agentops/traces.py"),
        ("monitor", "compat/codetrials/agentops/monitor.py"),
        ("monitor model", "compat/codetrials/agentops/monitor_model.py"),
        ("intervention", "compat/codetrials/agentops/intervention.py"),
        ("fallback", "compat/codetrials/agentops/fallback.py"),
        ("handoff", "compat/codetrials/agentops/handoff.py"),
        ("proof", "compat/codetrials/agentops/proof.py"),
        ("report", "compat/codetrials/agentops/report.py"),
        ("github artifacts", "compat/codetrials/agentops/github_artifacts.py"),
        ("intelligence link", "compat/codetrials/agentops/intelligence_link.py"),
        ("metrics", "compat/codetrials/agentops/metrics.py"),
        ("API", "compat/codetrials/agentops/api.py"),
        ("public benchmark", "compat/codetrials/agentops/public_benchmark.py"),
        ("pilot", "compat/codetrials/agentops/pilot.py"),
        ("benchmark suite", "compat/codetrials/agentops/benchmark_suite.py"),
        ("demo fixture", "compat/codetrials/agentops/demo_fixture.py"),
        ("demo pack", "compat/codetrials/agentops/demo_pack.py"),
        ("Python SDK", "sdk/python/codetrials_agentops/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/agentops.ts"),
        ("architecture doc", "docs/architecture/agentops-control-plane.md"),
        ("trust router doc", "docs/architecture/agent-trust-router.md"),
        ("early-warning doc", "docs/architecture/early-warning-monitor.md"),
        ("evidence flow doc", "docs/architecture/agentops-evidence-flow.md"),
        ("trust model doc", "docs/reliability/agent-trust-model.md"),
        ("routing policy doc", "docs/reliability/task-routing-policy.md"),
        ("prefix monitoring doc", "docs/reliability/prefix-risk-monitoring.md"),
        ("switching doc", "docs/reliability/agent-switching-and-human-handoff.md"),
        ("threat model", "docs/security/agentops-threat-model.md"),
        ("redaction doc", "docs/security/agentops-redaction-boundaries.md"),
        ("proof format doc", "docs/security/agentops-proof-format.md"),
        ("github integration doc", "docs/integrations/github-agentops-comments.md"),
        ("demo script", "docs/demo/agentops-demo-script.md"),
        ("readiness doc", "docs/engineering/v1.8-agentops-control-plane-readiness.md"),
        ("issue fixture", "fixtures/agentops/issues/backend-validation-bug.json"),
        ("PR fixture", "fixtures/agentops/prs/claude-backend-bugfix.json"),
        ("session fixture", "fixtures/agentops/sessions/risky-ci-touch-session.json"),
        ("github history fixture", "fixtures/agentops/github-history.json"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in required_files)

    test_files: tuple[tuple[str, str], ...] = (
        ("integration map tests", "tests/test_agentops_integration_map.py"),
        ("store tests", "tests/test_agentops_store.py"),
        ("task tests", "tests/test_agentops_tasks.py"),
        ("agent registry tests", "tests/test_agentops_agents.py"),
        ("benchmark tests", "tests/test_agentops_benchmark.py"),
        ("normalizer tests", "tests/test_agentops_normalize.py"),
        ("trust tests", "tests/test_agentops_trust.py"),
        ("routing policy tests", "tests/test_agentops_routing_policy.py"),
        ("router tests", "tests/test_agentops_router.py"),
        ("shadow tests", "tests/test_agentops_shadow.py"),
        ("trace tests", "tests/test_agentops_traces.py"),
        ("monitor tests", "tests/test_agentops_monitor.py"),
        ("monitor model tests", "tests/test_agentops_monitor_model.py"),
        ("intervention tests", "tests/test_agentops_intervention.py"),
        ("fallback/handoff tests", "tests/test_agentops_fallback_handoff.py"),
        ("proof tests", "tests/test_agentops_proof.py"),
        ("report tests", "tests/test_agentops_report.py"),
        ("github artifact tests", "tests/test_agentops_github_artifacts.py"),
        ("intelligence tests", "tests/test_agentops_intelligence.py"),
        ("metrics tests", "tests/test_agentops_metrics.py"),
        ("dashboard tests", "tests/test_agentops_dashboard.py"),
        ("API tests", "tests/test_agentops_api.py"),
        ("SDK tests", "tests/test_agentops_sdk.py"),
        ("public benchmark tests", "tests/test_agentops_public_benchmark.py"),
        ("benchmark suite tests", "tests/test_agentops_benchmark_suite.py"),
        ("demo pack tests", "tests/test_agentops_demo_pack.py"),
        ("docs tests", "tests/test_agentops_docs.py"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in test_files)

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "agentops command group smoke test", "compat/codetrials/cli.py",
            ("agentops_app = typer.Typer", "@agentops_app.command(\"init\")",
             "@agentops_app.command(\"route\")", "@agentops_app.command(\"proof\")")),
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
    checks.append(_optional_production_observability_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "agentops: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("agentops: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.agentops.benchmark import build_manifest, run_benchmark
        from codetrials.agentops.classify import classify_task
        from codetrials.agentops.intervention import build_intervention
        from codetrials.agentops.mine import (
            mine_from_github_fixture,
            task_from_issue_fixture,
        )
        from codetrials.agentops.monitor import evaluate_monitor
        from codetrials.agentops.normalize import normalize_benchmark
        from codetrials.agentops.proof import build_agentops_proof, verify_agentops_proof
        from codetrials.agentops.router import route_task
        from codetrials.agentops.routing_policy import compile_policy
        from codetrials.agentops.traces import extract_prefix_features, ingest_trace
        from codetrials.agentops.trust import build_trust_model

        fixtures = repo_root / "fixtures" / "agentops"
        mined = mine_from_github_fixture(fixtures / "github-history.json")
        classified = [classify_task(t) for t in mined]
        manifest = build_manifest([t.to_dict() for t in classified],
                                  ("fixture-good", "fixture-risky"), attempts=3)
        results = normalize_benchmark(run_benchmark(manifest))
        model = build_trust_model(results, repo_ref_hash="readiness")
        policy = compile_policy(model)
        task = task_from_issue_fixture(fixtures / "issues" / "backend-validation-bug.json")
        decision = route_task(task, policy, trust_model=model)
        features = extract_prefix_features(
            ingest_trace(fixtures / "sessions" / "risky-ci-touch-session.json"))
        monitor = evaluate_monitor(features, mode="enforce")
        intervention = build_intervention(monitor)
        proof = build_agentops_proof(
            classified_task={"tasks": [t.to_dict() for t in classified]},
            benchmark=results.to_dict(), trust_model=model.to_dict(),
            routing_decision=decision.to_dict(), trace_features=features.to_dict(),
            monitor_result=monitor.to_dict(), intervention=intervention.to_dict())
        ok = (
            bool(classified) and decision.decision != ""
            and monitor.decision in {"monitor_pause", "monitor_block"}
            and verify_agentops_proof(proof)
        )
        detail = (f"{len(classified)} tasks; route {decision.decision}; "
                  f"monitor {monitor.decision}; proof verified {verify_agentops_proof(proof)}")
        return ReadinessCheck("agentops: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("agentops: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.agentops.benchmark_suite import run_agentops_benchmark

        cases = run_agentops_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "agentops: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("agentops: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.agentops.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 12 and all(f.task.get("task_id") for f in fixtures)
        return ReadinessCheck(
            "agentops: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "agentops: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.agentops.demo_pack import generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-agentops-demo-") as temp:
            out = generate_demo_pack("trust-router-early-warning", Path(temp) / "pack",
                                     repo_root=repo_root)
            ok = (out / "README.md").is_file() and (out / "14-agentops-proof.json").is_file()
        return ReadinessCheck(
            "agentops: demo pack generation", "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("agentops: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/agentops/task.py",
        "compat/codetrials/agentops/traces.py",
        "tests/test_agentops_tasks.py",
        "tests/test_agentops_demo_pack.py",
        "docs/security/agentops-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file()
    )
    needles = ("raw_private_ref", "find_forbidden_keys", "public-safe")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "agentops: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}",
    )


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("AgentOps Control Plane", "codetrials agentops", "codetrials v1.8 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "agentops: README", "ok" if ok else "fail",
        "v1.8 AgentOps documented" if ok else f"missing markers: {missing}",
    )


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "AgentOps Control Plane" in text
    return ReadinessCheck(
        "agentops: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    )


def _optional_live_agent_check() -> ReadinessCheck:
    return ReadinessCheck(
        "agentops: live agent CLIs (optional)", "warn",
        "optional live vendor agent CLIs are intentionally not required for v1.8",
    )


def _optional_production_observability_check() -> ReadinessCheck:
    return ReadinessCheck(
        "agentops: production observability access (optional)", "warn",
        "optional production observability access is intentionally fixture-first in v1.8",
    )


def v1_8_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v1_8_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_8_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.8 readiness (AgentOps Control Plane)",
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
    summary = v1_8_readiness_summary(checks)
    payload = {
        "milestone": "v1.8",
        "name": "AgentOps Control Plane",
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
        v1_8_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks
    )
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v1.8 AgentOps readiness</title></head><body>"
        "<h1>CodeTrials v1.8 readiness</h1><p>AgentOps Control Plane</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n",
        encoding="utf-8")
    return directory
