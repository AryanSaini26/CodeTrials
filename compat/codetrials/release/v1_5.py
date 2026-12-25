"""v1.5 readiness for the AppSec Digital Twin and Validation Lab milestone."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def v1_5_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []
    _map = "docs/engineering/v1.5-appsec-digital-twin-integration-map.md"
    required = (
        ("integration map", _map),
        ("twin storage", "compat/codetrials/appsec_twin/store.py"),
        ("twin model", "compat/codetrials/appsec_twin/model.py"),
        ("surface discovery", "compat/codetrials/appsec_twin/discover.py"),
        ("route discovery", "compat/codetrials/appsec_twin/routes.py"),
        ("auth model", "compat/codetrials/appsec_twin/auth.py"),
        ("data model", "compat/codetrials/appsec_twin/data.py"),
        ("twin compose", "compat/codetrials/appsec_twin/compose.py"),
        ("seed personas", "compat/codetrials/appsec_twin/seed.py"),
        ("validation reasons", "compat/codetrials/validation/reasons.py"),
        ("validation storage", "compat/codetrials/validation/store.py"),
        ("scenario DSL", "compat/codetrials/validation/dsl.py"),
        ("campaigns", "compat/codetrials/validation/campaign.py"),
        ("runner", "compat/codetrials/validation/runner.py"),
        ("dispatch", "compat/codetrials/validation/validators/dispatch.py"),
        ("dependency validator", "compat/codetrials/validation/validators/dependency.py"),
        ("supply-chain validator", "compat/codetrials/validation/validators/supply_chain.py"),
        ("exploit graph", "compat/codetrials/validation/exploit_graph.py"),
        ("validation proof", "compat/codetrials/validation/proof.py"),
        ("regression packs", "compat/codetrials/validation/regression.py"),
        ("remediation link", "compat/codetrials/validation/remediation_link.py"),
        ("PR gate", "compat/codetrials/validation/pr_gate.py"),
        ("scheduler", "compat/codetrials/validation/scheduler.py"),
        ("validation packs", "compat/codetrials/validation/packs.py"),
        ("intelligence link", "compat/codetrials/validation/intelligence_link.py"),
        ("metrics", "compat/codetrials/validation/metrics.py"),
        ("benchmark", "compat/codetrials/validation/benchmark.py"),
        ("appsec API", "compat/codetrials/appsec_twin/api.py"),
        ("validation API", "compat/codetrials/validation/api.py"),
        ("demo repo", "compat/codetrials/appsec_twin/demo_repo.py"),
        ("demo pack", "compat/codetrials/appsec_twin/demo_pack.py"),
        ("Python SDK", "sdk/python/codetrials_appsec/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/appsec.ts"),
        ("architecture doc", "docs/architecture/appsec-digital-twin.md"),
        ("threat model", "docs/security/appsec-digital-twin-threat-model.md"),
        ("proof format doc", "docs/security/validation-proof-format.md"),
        ("safety boundaries doc", "docs/security/validation-safety-boundaries.md"),
        ("CI integration doc", "docs/integrations/appsec-validation-ci.md"),
        ("demo script", "docs/demo/appsec-twin-demo-script.md"),
        ("readiness doc", "docs/engineering/v1.5-appsec-digital-twin-readiness.md"),
        ("fastapi fixture", "fixtures/appsec/fastapi-app/main.py"),
    )
    for name, relative in required:
        ok = _present(repo_root, relative)
        checks.append(ReadinessCheck(
            f"appsec: {name}", "ok" if ok else "fail",
            f"{relative} present" if ok else f"{relative} missing",
        ))

    checks.append(_discovery_check())
    checks.append(_validation_check())
    checks.append(_proof_check())
    checks.append(_benchmark_check())

    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "AppSec Digital Twin" in text
    checks.append(ReadinessCheck(
        "appsec: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    ))
    return checks


def _fixture(repo_root: Path) -> Path:
    return repo_root / "fixtures" / "appsec" / "fastapi-app"


def _discovery_check() -> ReadinessCheck:
    try:
        from codetrials.appsec_twin.auth import infer_auth_model
        from codetrials.appsec_twin.discover import discover_surface

        root = Path(__file__).resolve().parents[3]
        surface = discover_surface(_fixture(root))
        auth = infer_auth_model(_fixture(root))
        ok = bool(surface.routes) and bool(auth.route_auth)
        return ReadinessCheck("appsec: discovery", "ok" if ok else "fail",
                              f"{len(surface.routes)} routes, {len(auth.route_auth)} auth rules")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("appsec: discovery", "fail", f"could not run: {error}")


def _validation_check() -> ReadinessCheck:
    import tempfile

    try:
        from codetrials.appsec_twin.auth import infer_auth_model
        from codetrials.appsec_twin.discover import discover_surface
        from codetrials.appsec_twin.store import init_layout, save_latest
        from codetrials.validation.campaign import generate_by_category
        from codetrials.validation.runner import run_campaign
        from codetrials.validation.store import init_layout as val_init

        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory(prefix="codetrials-v15-") as tmp:
            repo = Path(tmp)
            (repo / ".codetrials" / "kernel").mkdir(parents=True)
            init_layout(repo)
            save_latest(repo, "surface.json", discover_surface(_fixture(root)).to_dict())
            save_latest(repo, "auth-model.json", infer_auth_model(_fixture(root)).to_dict())
            val_init(repo)
            result = run_campaign(repo, generate_by_category("twin_v15", "idor"))
            ok = any(r.status == "validated" for r in result.results)
        return ReadinessCheck("appsec: validation", "ok" if ok else "fail",
                              "idor campaign reproduces an exploit path")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("appsec: validation", "fail", f"could not run: {error}")


def _proof_check() -> ReadinessCheck:
    import tempfile

    try:
        from codetrials.appsec_twin.auth import infer_auth_model
        from codetrials.appsec_twin.discover import discover_surface
        from codetrials.appsec_twin.store import init_layout, save_latest
        from codetrials.validation.campaign import generate_by_category
        from codetrials.validation.proof import (
            build_validation_proof,
            verify_validation_proof,
        )
        from codetrials.validation.runner import run_campaign
        from codetrials.validation.store import init_layout as val_init
        from codetrials.validation.store import save_record

        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory(prefix="codetrials-v15p-") as tmp:
            repo = Path(tmp)
            (repo / ".codetrials" / "kernel").mkdir(parents=True)
            init_layout(repo)
            save_latest(repo, "surface.json", discover_surface(_fixture(root)).to_dict())
            save_latest(repo, "auth-model.json", infer_auth_model(_fixture(root)).to_dict())
            val_init(repo)
            result = run_campaign(repo, generate_by_category("twin_v15p", "idor"))
            save_record(repo, "runs", result.run_id, result.to_dict())
            proof = build_validation_proof(repo, result.run_id)
            ok = verify_validation_proof(proof)
        return ReadinessCheck("appsec: proof verifies", "ok" if ok else "fail",
                              "signed validation proof verifies")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("appsec: proof verifies", "fail", f"could not run: {error}")


def _benchmark_check() -> ReadinessCheck:
    try:
        from codetrials.validation.benchmark import run_validation_benchmark

        cases = run_validation_benchmark("access-control-mvp")
        ok = bool(cases) and all(c.proof_verified for c in cases)
        return ReadinessCheck("appsec: benchmark", "ok" if ok else "fail",
                              f"{len(cases)} benchmark cases, proofs verify")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("appsec: benchmark", "fail", f"could not run: {error}")


def v1_5_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v1_5_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_5_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.5 readiness (AppSec Digital Twin)",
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
    summary = v1_5_readiness_summary(checks)
    (directory / "v1.5-appsec-digital-twin-readiness.json").write_text(
        json.dumps({"summary": summary,
                    "checks": [{"name": c.name, "status": c.status, "detail": c.detail}
                               for c in checks]}, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "v1.5-appsec-digital-twin-readiness.md").write_text(
        v1_5_readiness_markdown(checks), encoding="utf-8",
    )
    rows = "".join(
        f"<tr><td>{c.name}</td><td>{c.status}</td><td>{c.detail}</td></tr>" for c in checks
    )
    (directory / "v1.5-appsec-digital-twin-readiness.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>v1.5 readiness</title>"
        f"</head><body><h1>CodeTrials v1.5 readiness</h1><p>ok {summary['ok']} · "
        f"warn {summary['warn']} · fail {summary['fail']}</p>"
        f"<table border='1' cellpadding='6'>{rows}</table></body></html>\n",
        encoding="utf-8",
    )
    return directory
