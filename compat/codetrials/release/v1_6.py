"""v1.6 readiness for the AI Release Assurance Control Plane milestone."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def v1_6_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []
    _map = "docs/engineering/v1.6-ai-release-assurance-integration-map.md"
    required = (
        ("integration map", _map),
        ("reasons", "compat/codetrials/release_assurance/reasons.py"),
        ("storage", "compat/codetrials/release_assurance/store.py"),
        ("evidence collector", "compat/codetrials/release_assurance/collect.py"),
        ("candidate model", "compat/codetrials/release_assurance/model.py"),
        ("service map", "compat/codetrials/release_assurance/service_map.py"),
        ("blast radius", "compat/codetrials/release_assurance/blast_radius.py"),
        ("risk profile", "compat/codetrials/release_assurance/risk_profile.py"),
        ("policy", "compat/codetrials/release_assurance/policy.py"),
        ("plan", "compat/codetrials/release_assurance/plan.py"),
        ("simulation", "compat/codetrials/release_assurance/simulate.py"),
        ("gate", "compat/codetrials/release_assurance/gate.py"),
        ("monitor pack", "compat/codetrials/release_assurance/monitor_pack.py"),
        ("telemetry", "compat/codetrials/release_assurance/telemetry.py"),
        ("outcome", "compat/codetrials/release_assurance/outcome.py"),
        ("rollback", "compat/codetrials/release_assurance/rollback.py"),
        ("attestation", "compat/codetrials/release_assurance/attestation.py"),
        ("evidence bundle", "compat/codetrials/release_assurance/evidence.py"),
        ("PR artifacts", "compat/codetrials/release_assurance/pr.py"),
        ("deploy providers", "compat/codetrials/release_assurance/providers.py"),
        ("observability", "compat/codetrials/release_assurance/observability.py"),
        ("failure classifier", "compat/codetrials/release_assurance/failure.py"),
        ("intelligence link", "compat/codetrials/release_assurance/intelligence_link.py"),
        ("compliance", "compat/codetrials/release_assurance/compliance.py"),
        ("metrics", "compat/codetrials/release_assurance/metrics.py"),
        ("benchmark", "compat/codetrials/release_assurance/benchmark.py"),
        ("demo repo", "compat/codetrials/release_assurance/demo_repo.py"),
        ("demo pack", "compat/codetrials/release_assurance/demo_pack.py"),
        ("API", "compat/codetrials/release_assurance/api.py"),
        ("Python SDK", "sdk/python/codetrials_release/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/release.ts"),
        ("architecture doc", "docs/architecture/ai-release-assurance-control-plane.md"),
        ("evidence graph doc", "docs/architecture/release-evidence-graph.md"),
        ("threat model", "docs/security/release-assurance-threat-model.md"),
        ("attestation doc", "docs/security/release-attestation-format.md"),
        ("redaction doc", "docs/security/release-redaction-boundaries.md"),
        ("risk profile doc", "docs/reliability/release-risk-profile.md"),
        ("monitor pack doc", "docs/reliability/monitor-pack-format.md"),
        ("outcome doc", "docs/reliability/post-release-outcome-evaluation.md"),
        ("rollback doc", "docs/reliability/rollback-plan-format.md"),
        ("compliance doc", "docs/compliance/release-evidence-mapping.md"),
        ("github integration doc", "docs/integrations/github-release-assurance.md"),
        ("observability doc", "docs/integrations/observability-fixture-adapters.md"),
        ("demo script", "docs/demo/release-assurance-demo-script.md"),
        ("readiness doc", "docs/engineering/v1.6-ai-release-assurance-readiness.md"),
        ("payment fixture", "fixtures/releases/ai-pr-payment-change.json"),
        ("telemetry fixture", "fixtures/releases/telemetry/payment-regression.json"),
    )
    for name, relative in required:
        ok = _present(repo_root, relative)
        checks.append(ReadinessCheck(
            f"release: {name}", "ok" if ok else "fail",
            f"{relative} present" if ok else f"{relative} missing",
        ))

    checks.append(_pipeline_check(repo_root))
    checks.append(_attestation_check(repo_root))
    checks.append(_outcome_check(repo_root))
    checks.append(_benchmark_check())

    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "AI Release Assurance Control Plane" in text
    checks.append(ReadinessCheck(
        "release: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    ))
    return checks


def _payment_fixture(repo_root: Path) -> dict[str, object]:
    from typing import cast

    path = repo_root / "fixtures" / "releases" / "ai-pr-payment-change.json"
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return cast("dict[str, object]", loaded) if isinstance(loaded, dict) else {}


def _build_pipeline(repo_root: Path):  # type: ignore[no-untyped-def]
    from codetrials.release_assurance.blast_radius import build_blast_radius
    from codetrials.release_assurance.collect import collect_from_payload, pr_header
    from codetrials.release_assurance.gate import evaluate_gate
    from codetrials.release_assurance.model import build_candidate
    from codetrials.release_assurance.plan import build_plan
    from codetrials.release_assurance.policy import compile_policy
    from codetrials.release_assurance.risk_profile import build_risk_profile
    from codetrials.release_assurance.service_map import build_service_map

    payload = _payment_fixture(repo_root)
    header = pr_header(payload)
    context = collect_from_payload(payload)
    candidate = build_candidate(header, context.context_hash, "repo")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    profile = build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())
    plan = build_plan(profile.to_dict(), compile_policy(repo_root))
    gate = evaluate_gate(
        candidate.to_dict(), context.to_dict(), profile.to_dict(), plan.to_dict(),
        mode="enforce", monitor_pack_present=True, rollback_plan_present=True,
        rollback_available=bool(header.get("rollback_available")))
    return candidate, context, profile, blast, plan, gate


def _pipeline_check(repo_root: Path) -> ReadinessCheck:
    try:
        _, _, profile, _, _, gate = _build_pipeline(repo_root)
        ok = profile.overall_risk in ("high", "critical") and gate.decision in (
            "release_allowed_with_monitoring", "release_requires_approval")
        return ReadinessCheck("release: pipeline", "ok" if ok else "fail",
                              f"payment change -> {gate.decision}")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("release: pipeline", "fail", f"could not run: {error}")


def _attestation_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release_assurance.attestation import (
            build_release_attestation,
            verify_release_attestation,
        )

        candidate, context, profile, blast, plan, gate = _build_pipeline(repo_root)
        attestation = build_release_attestation(
            candidate=candidate.to_dict(), evidence=context.to_dict(),
            risk_profile=profile.to_dict(), blast_radius=blast.to_dict(),
            plan=plan.to_dict(), gate_result=gate.to_dict(), monitor_pack=None,
            outcome=None, rollback_plan=None)
        ok = verify_release_attestation(attestation)
        return ReadinessCheck("release: attestation", "ok" if ok else "fail",
                              "signed release attestation verifies")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("release: attestation", "fail", f"could not run: {error}")


def _outcome_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release_assurance.outcome import evaluate_outcome
        from codetrials.release_assurance.telemetry import load_telemetry

        tel = repo_root / "fixtures" / "releases" / "telemetry" / "payment-regression.json"
        outcome = evaluate_outcome(load_telemetry(tel).to_dict(), candidate_id="ctrel_x")
        ok = outcome.decision == "release_outcome_unsafe" and outcome.rollback_required
        return ReadinessCheck("release: outcome", "ok" if ok else "fail",
                              "payment regression -> unsafe + rollback required")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("release: outcome", "fail", f"could not run: {error}")


def _benchmark_check() -> ReadinessCheck:
    try:
        from codetrials.release_assurance.benchmark import run_release_benchmark

        cases = run_release_benchmark("all")
        ok = bool(cases) and all(c.matched for c in cases)
        return ReadinessCheck("release: benchmark", "ok" if ok else "fail",
                              f"{len(cases)} scenarios matched expected decisions")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("release: benchmark", "fail", f"could not run: {error}")


def v1_6_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v1_6_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_6_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.6 readiness (AI Release Assurance Control Plane)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
    ]
    lines += [f"- [{c.status}] {c.name}: {c.detail}" for c in checks]
    lines.append("")
    return "\n".join(lines)


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v1_6_readiness_summary(checks)
    (directory / "v1.6-ai-release-assurance-readiness.json").write_text(
        json.dumps({"summary": summary,
                    "checks": [{"name": c.name, "status": c.status, "detail": c.detail}
                               for c in checks]}, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "v1.6-ai-release-assurance-readiness.md").write_text(
        v1_6_readiness_markdown(checks), encoding="utf-8",
    )
    rows = "".join(
        f"<tr><td>{c.name}</td><td>{c.status}</td><td>{c.detail}</td></tr>" for c in checks
    )
    (directory / "v1.6-ai-release-assurance-readiness.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>v1.6 readiness</title>"
        f"</head><body><h1>CodeTrials v1.6 readiness</h1><p>ok {summary['ok']} · "
        f"warn {summary['warn']} · fail {summary['fail']}</p>"
        f"<table border='1' cellpadding='6'>{rows}</table></body></html>\n",
        encoding="utf-8",
    )
    return directory
