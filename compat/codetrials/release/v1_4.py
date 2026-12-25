"""v1.4 readiness for the Verified Remediation Factory milestone."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def v1_4_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []
    _map = "docs/engineering/v1.4-verified-remediation-factory-integration-map.md"
    required = (
        ("integration map", _map),
        ("reason codes", "compat/codetrials/remediation/reasons.py"),
        ("storage", "compat/codetrials/remediation/store.py"),
        ("finding model", "compat/codetrials/remediation/model.py"),
        ("importers", "compat/codetrials/remediation/importers.py"),
        ("dedupe", "compat/codetrials/remediation/dedupe.py"),
        ("exploitability", "compat/codetrials/remediation/exploitability.py"),
        ("dependency verifier", "compat/codetrials/remediation/verify_dependency.py"),
        ("secret verifier", "compat/codetrials/remediation/verify_secret.py"),
        ("code verifier", "compat/codetrials/remediation/verify_code.py"),
        ("repair patterns", "compat/codetrials/remediation/patterns.py"),
        ("planner", "compat/codetrials/remediation/planner.py"),
        ("test generator", "compat/codetrials/remediation/testgen.py"),
        ("attempt runner", "compat/codetrials/remediation/attempt.py"),
        ("patch verifier", "compat/codetrials/remediation/patch_verify.py"),
        ("risk delta", "compat/codetrials/remediation/risk_delta.py"),
        ("unsafe-patch detector", "compat/codetrials/remediation/unsafe_patch.py"),
        ("workflows", "compat/codetrials/remediation/workflows/engine.py"),
        ("PR artifacts", "compat/codetrials/remediation/pr.py"),
        ("remediation proof", "compat/codetrials/remediation/proof.py"),
        ("evidence link", "compat/codetrials/remediation/evidence_link.py"),
        ("attack suite", "compat/codetrials/remediation/attacks.py"),
        ("intelligence link", "compat/codetrials/remediation/intelligence_link.py"),
        ("metrics", "compat/codetrials/remediation/metrics.py"),
        ("API", "compat/codetrials/remediation/api.py"),
        ("benchmark", "compat/codetrials/remediation/benchmark.py"),
        ("demo repo", "compat/codetrials/remediation/demo_repo.py"),
        ("demo pack", "compat/codetrials/remediation/demo_pack.py"),
        ("Python SDK", "sdk/python/codetrials_remediation/__init__.py"),
        ("TypeScript SDK", "sdk/typescript/src/remediation.ts"),
        ("architecture doc", "docs/architecture/verified-remediation-factory.md"),
        ("threat model", "docs/security/remediation-threat-model.md"),
        ("exploitability proof doc", "docs/security/exploitability-proof-format.md"),
        ("remediation proof doc", "docs/security/remediation-proof-format.md"),
        ("unsafe-patch doc", "docs/security/unsafe-ai-patch-detection.md"),
        ("SARIF import doc", "docs/integrations/codeql-sarif-import.md"),
        ("demo script", "docs/demo/remediation-demo-script.md"),
        ("readiness doc", "docs/engineering/v1.4-verified-remediation-readiness.md"),
        ("SARIF fixture", "fixtures/remediation/codeql-sqli.sarif"),
    )
    for name, relative in required:
        ok = _present(repo_root, relative)
        checks.append(ReadinessCheck(
            f"remediation: {name}", "ok" if ok else "fail",
            f"{relative} present" if ok else f"{relative} missing",
        ))

    checks.append(_importer_check())
    checks.append(_workflow_check())
    checks.append(_attack_suite_check())
    checks.append(_proof_check())

    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    documented = "Verified Remediation Factory" in text
    checks.append(ReadinessCheck(
        "remediation: changelog", "ok" if documented else "fail",
        "milestone documented" if documented else "milestone missing",
    ))
    return checks


def _importer_check() -> ReadinessCheck:
    try:
        from codetrials.remediation.importers import IMPORT_FORMATS

        ok = len(IMPORT_FORMATS) == 8
        return ReadinessCheck("remediation: importers", "ok" if ok else "fail",
                              f"{len(IMPORT_FORMATS)} import formats")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("remediation: importers", "fail", f"could not run: {error}")


def _workflow_check() -> ReadinessCheck:
    import tempfile

    try:
        from codetrials.remediation.model import Finding, finding_from_dict
        from codetrials.remediation.workflows.engine import run_remediation
        from codetrials.remediation.workflows.patches import safe_patch_for

        with tempfile.TemporaryDirectory(prefix="codetrials-v14-") as tmp:
            repo = Path(tmp)
            (repo / ".codetrials" / "kernel").mkdir(parents=True)
            finding = finding_from_dict({
                "finding_id": "ctfnd_v14", "source": "codeql", "source_finding_id": "1",
                "category": "sqli", "severity": "high", "confidence": "high",
                "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
                "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
            })
            assert isinstance(finding, Finding)
            result = run_remediation(repo, finding, patch_diff=safe_patch_for(finding))
            ok = result.decision == "verified_fix"
        return ReadinessCheck("remediation: workflow", "ok" if ok else "fail",
                              "safe SQLi remediation verifies end-to-end")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("remediation: workflow", "fail", f"could not run: {error}")


def _attack_suite_check() -> ReadinessCheck:
    try:
        from codetrials.remediation.attacks import run_all_attacks

        results = run_all_attacks()
        passed = sum(1 for r in results if r.defended)
        ok = bool(results) and passed == len(results)
        return ReadinessCheck("remediation: attack suite", "ok" if ok else "fail",
                              f"{passed}/{len(results)} scenarios handled")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("remediation: attack suite", "fail", f"could not run: {error}")


def _proof_check() -> ReadinessCheck:
    import tempfile

    try:
        from codetrials.remediation.model import Finding, finding_from_dict
        from codetrials.remediation.proof import (
            build_remediation_proof,
            verify_remediation_proof,
        )
        from codetrials.remediation.store import (
            init_layout,
            save_finding_artifact,
            save_record,
        )
        from codetrials.remediation.workflows.engine import run_remediation
        from codetrials.remediation.workflows.patches import safe_patch_for

        with tempfile.TemporaryDirectory(prefix="codetrials-v14-") as tmp:
            repo = Path(tmp)
            (repo / ".codetrials" / "kernel").mkdir(parents=True)
            init_layout(repo)
            finding = finding_from_dict({
                "finding_id": "ctfnd_v14p", "source": "codeql", "source_finding_id": "1",
                "category": "sqli", "severity": "high", "confidence": "high",
                "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
                "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
            })
            assert isinstance(finding, Finding)
            save_record(repo, "findings", finding.finding_id, finding.to_dict())
            result = run_remediation(repo, finding, patch_diff=safe_patch_for(finding))
            save_record(repo, "verification", f"{finding.finding_id}-risk-delta",
                        result.risk_delta.to_dict())
            save_finding_artifact(repo, finding.finding_id, "attempt-latest.json",
                                  result.attempt.to_dict())
            proof = build_remediation_proof(repo, finding.finding_id)
            ok = verify_remediation_proof(proof) and proof.decision == "verified_fix"
        return ReadinessCheck("remediation: proof verifies", "ok" if ok else "fail",
                              "signed remediation proof verifies")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("remediation: proof verifies", "fail", f"could not run: {error}")


def v1_4_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v1_4_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_4_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.4 readiness (Verified Remediation Factory)",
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
    summary = v1_4_readiness_summary(checks)
    (directory / "v1.4-verified-remediation-readiness.json").write_text(
        json.dumps({"summary": summary,
                    "checks": [{"name": c.name, "status": c.status, "detail": c.detail}
                               for c in checks]}, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "v1.4-verified-remediation-readiness.md").write_text(
        v1_4_readiness_markdown(checks), encoding="utf-8",
    )
    rows = "".join(
        f"<tr><td>{c.name}</td><td>{c.status}</td><td>{c.detail}</td></tr>" for c in checks
    )
    (directory / "v1.4-verified-remediation-readiness.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>v1.4 readiness</title>"
        f"</head><body><h1>CodeTrials v1.4 readiness</h1><p>ok {summary['ok']} · "
        f"warn {summary['warn']} · fail {summary['fail']}</p>"
        f"<table border='1' cellpadding='6'>{rows}</table></body></html>\n",
        encoding="utf-8",
    )
    return directory
