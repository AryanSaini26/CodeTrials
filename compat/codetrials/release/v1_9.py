"""v1.9 readiness for the AgentOps Rollout Intelligence + FinOps milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v1.9-agentops-rollout-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"rollout: {name}",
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
    return ReadinessCheck(f"rollout: {name}", "ok" if ok else "fail", detail)


def v1_9_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the deterministic v1.9 readiness checklist."""
    checks: list[ReadinessCheck] = []

    required_files: tuple[tuple[str, str], ...] = (
        ("integration map",
         "docs/engineering/v1.9-agentops-rollout-intelligence-integration-map.md"),
        ("reasons", "compat/codetrials/rollout/reasons.py"),
        ("storage", "compat/codetrials/rollout/store.py"),
        ("evidence", "compat/codetrials/rollout/evidence.py"),
        ("scope", "compat/codetrials/rollout/scope.py"),
        ("common", "compat/codetrials/rollout/common.py"),
        ("census", "compat/codetrials/rollout/census.py"),
        ("adoption", "compat/codetrials/rollout/adoption.py"),
        ("retention", "compat/codetrials/rollout/retention.py"),
        ("cost", "compat/codetrials/rollout/cost.py"),
        ("finops", "compat/codetrials/rollout/finops.py"),
        ("value", "compat/codetrials/rollout/value.py"),
        ("review burden", "compat/codetrials/rollout/review_burden.py"),
        ("risk", "compat/codetrials/rollout/risk.py"),
        ("policy compliance", "compat/codetrials/rollout/policy_compliance.py"),
        ("governance", "compat/codetrials/rollout/governance.py"),
        ("portfolio", "compat/codetrials/rollout/portfolio.py"),
        ("simulator", "compat/codetrials/rollout/simulator.py"),
        ("recommend", "compat/codetrials/rollout/recommend.py"),
        ("delegation", "compat/codetrials/rollout/delegation.py"),
        ("policy update", "compat/codetrials/rollout/policy_update.py"),
        ("proof", "compat/codetrials/rollout/proof.py"),
        ("pipeline", "compat/codetrials/rollout/pipeline.py"),
        ("report", "compat/codetrials/rollout/report.py"),
        ("github artifacts", "compat/codetrials/rollout/github_artifacts.py"),
        ("intelligence link", "compat/codetrials/rollout/intelligence_link.py"),
        ("API", "compat/codetrials/rollout/api.py"),
        ("benchmark suite", "compat/codetrials/rollout/benchmark_suite.py"),
        ("demo fixture", "compat/codetrials/rollout/demo_fixture.py"),
        ("demo pack", "compat/codetrials/rollout/demo_pack.py"),
        ("pilot", "compat/codetrials/rollout/pilot.py"),
        ("Python SDK", "sdk/python/codetrials_rollout/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/rollout.ts"),
        ("architecture doc", "docs/architecture/agentops-rollout-intelligence.md"),
        ("evidence model doc", "docs/architecture/agent-rollout-evidence-model.md"),
        ("census doc", "docs/architecture/agent-census.md"),
        ("adoption/retention doc", "docs/reliability/adoption-retention-analysis.md"),
        ("value proxy doc", "docs/reliability/value-proxy-methodology.md"),
        ("review burden doc", "docs/reliability/review-burden-analysis.md"),
        ("finops policy doc", "docs/finops/agent-finops-policy.md"),
        ("cost buckets doc", "docs/finops/agent-cost-buckets.md"),
        ("threat model", "docs/security/rollout-threat-model.md"),
        ("redaction doc", "docs/security/rollout-redaction-boundaries.md"),
        ("proof format doc", "docs/security/rollout-proof-format.md"),
        ("delegation doc", "docs/governance/safe-delegation-matrix.md"),
        ("compliance doc", "docs/governance/policy-compliance-analysis.md"),
        ("demo script", "docs/demo/rollout-demo-script.md"),
        ("readiness doc", "docs/engineering/v1.9-agentops-rollout-readiness.md"),
        ("PR history fixture", "fixtures/rollout/pr-history.json"),
        ("release history fixture", "fixtures/rollout/release-history.json"),
        ("incident history fixture", "fixtures/rollout/incident-history.json"),
        ("README", "README.md"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in required_files)

    test_files: tuple[tuple[str, str], ...] = (
        ("integration map tests", "tests/test_rollout_integration_map.py"),
        ("store tests", "tests/test_rollout_store.py"),
        ("evidence tests", "tests/test_rollout_evidence.py"),
        ("scope tests", "tests/test_rollout_scope.py"),
        ("census tests", "tests/test_rollout_census.py"),
        ("adoption tests", "tests/test_rollout_adoption.py"),
        ("retention tests", "tests/test_rollout_retention.py"),
        ("cost tests", "tests/test_rollout_cost.py"),
        ("finops tests", "tests/test_rollout_finops.py"),
        ("value tests", "tests/test_rollout_value.py"),
        ("review burden tests", "tests/test_rollout_review_burden.py"),
        ("risk tests", "tests/test_rollout_risk.py"),
        ("policy compliance tests", "tests/test_rollout_policy_compliance.py"),
        ("governance tests", "tests/test_rollout_governance.py"),
        ("portfolio tests", "tests/test_rollout_portfolio.py"),
        ("simulator tests", "tests/test_rollout_simulator.py"),
        ("recommend tests", "tests/test_rollout_recommend.py"),
        ("delegation tests", "tests/test_rollout_delegation.py"),
        ("policy update tests", "tests/test_rollout_policy_update.py"),
        ("proof tests", "tests/test_rollout_proof.py"),
        ("report tests", "tests/test_rollout_report.py"),
        ("github artifact tests", "tests/test_rollout_github_artifacts.py"),
        ("intelligence tests", "tests/test_rollout_intelligence.py"),
        ("dashboard tests", "tests/test_rollout_dashboard.py"),
        ("API tests", "tests/test_rollout_api.py"),
        ("SDK tests", "tests/test_rollout_sdk.py"),
        ("benchmark suite tests", "tests/test_rollout_benchmark_suite.py"),
        ("demo pack tests", "tests/test_rollout_demo_pack.py"),
        ("docs tests", "tests/test_rollout_docs.py"),
    )
    checks.extend(_file_check(repo_root, name, rel) for name, rel in test_files)

    checks.extend((
        _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
        _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
        _contains_check(repo_root, "pytest check", "pyproject.toml",
                        ("[tool.pytest.ini_options]",)),
        _contains_check(
            repo_root, "rollout command group smoke test", "compat/codetrials/cli.py",
            ("@rollout_app.command(\"collect\")", "@rollout_app.command(\"report\")",
             "@ro_proof_app.command(\"latest\")", "@v1_9_app.command(\"readiness\")")),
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
    checks.append(_optional_billing_integration_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "rollout: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("rollout: release check", "fail", f"could not run: {error}")


def _pipeline_smoke_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.rollout.evidence import collect_evidence, find_forbidden_keys
        from codetrials.rollout.pipeline import build_proof, run_pipeline
        from codetrials.rollout.proof import verify_rollout_proof

        fixtures = repo_root / "fixtures" / "rollout"
        pr = json.loads((fixtures / "pr-history.json").read_text(encoding="utf-8"))
        rel = json.loads((fixtures / "release-history.json").read_text(encoding="utf-8"))
        inc = json.loads((fixtures / "incident-history.json").read_text(encoding="utf-8"))
        evidence = collect_evidence(repo_root, pr_history=pr, release_history=rel,
                                    incident_history=inc)
        artifacts = run_pipeline(evidence, repo_root=repo_root)
        proof = build_proof(artifacts)
        forbidden = find_forbidden_keys(artifacts.as_map()) + find_forbidden_keys(proof.to_dict())
        ok = bool(evidence.rows) and verify_rollout_proof(proof) and not forbidden
        detail = (f"{len(evidence.rows)} rows; proof verified {verify_rollout_proof(proof)}; "
                  f"forbidden keys {len(forbidden)}")
        return ReadinessCheck("rollout: end-to-end smoke", "ok" if ok else "fail", detail)
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("rollout: end-to-end smoke", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.rollout.benchmark_suite import run_rollout_benchmark

        cases = run_rollout_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck(
            "rollout: benchmark suite", "ok" if ok else "fail",
            f"{sum(1 for c in cases if c.matched)}/{len(cases)} scenarios matched",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("rollout: benchmark suite", "fail", f"could not run: {error}")


def _demo_fixture_check() -> ReadinessCheck:
    try:
        from codetrials.rollout.demo_fixture import DEMO_SCENARIOS, build_demo_fixture

        fixtures = [build_demo_fixture(s) for s in DEMO_SCENARIOS]
        ok = len(fixtures) == 9 and all(f.evidence.evidence_id for f in fixtures)
        return ReadinessCheck(
            "rollout: demo fixture generation", "ok" if ok else "fail",
            f"{len(fixtures)} demo fixtures generated",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "rollout: demo fixture generation", "fail", f"could not run: {error}")


def _demo_pack_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.rollout.demo_pack import generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-rollout-demo-") as temp:
            out = generate_demo_pack("org-agent-rollout", Path(temp) / "pack",
                                     repo_root=repo_root)
            ok = (out / "README.md").is_file() and (out / "16-rollout-proof.json").is_file()
        return ReadinessCheck(
            "rollout: demo pack generation", "ok" if ok else "fail",
            "demo pack layout generated in a temporary directory",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("rollout: demo pack generation", "fail", f"could not run: {error}")


def _redaction_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/rollout/evidence.py",
        "tests/test_rollout_evidence.py",
        "docs/security/rollout-redaction-boundaries.md",
    )
    text = "\n".join(
        (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for rel in paths if (repo_root / rel).is_file()
    )
    needles = ("find_forbidden_keys", "aggregate-only", "individual")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "rollout: redaction tests", "ok" if ok else "fail",
        "redaction/privacy assertions and docs present" if ok else f"missing markers: {missing}",
    )


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = ("Rollout Intelligence", "codetrials rollout", "codetrials v1.9 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "rollout: README", "ok" if ok else "fail",
        "v1.9 Rollout Intelligence documented" if ok else f"missing markers: {missing}",
    )


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Rollout Intelligence" in text
    return ReadinessCheck(
        "rollout: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    )


def _optional_live_agent_check() -> ReadinessCheck:
    return ReadinessCheck(
        "rollout: live agent CLIs (optional)", "warn",
        "optional live vendor agent CLIs are intentionally not required for v1.9",
    )


def _optional_billing_integration_check() -> ReadinessCheck:
    return ReadinessCheck(
        "rollout: billing integration (optional)", "warn",
        "optional billing/cost-provider integration is intentionally out of scope in v1.9",
    )


def v1_9_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v1_9_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_9_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.9 readiness (AgentOps Rollout Intelligence + FinOps)",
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
    summary = v1_9_readiness_summary(checks)
    payload = {
        "milestone": "v1.9",
        "name": "AgentOps Rollout Intelligence + FinOps",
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
        v1_9_readiness_markdown(checks), encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td>"
        "</tr>"
        for c in checks
    )
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v1.9 rollout readiness</title></head><body>"
        "<h1>CodeTrials v1.9 readiness</h1><p>AgentOps Rollout Intelligence + FinOps</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Public-safe readiness report generated from local fixture checks.</em></p>"
        "</body></html>\n",
        encoding="utf-8")
    return directory
