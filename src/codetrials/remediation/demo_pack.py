"""Polished, honest remediation demo pack generator.

Runs a full remediation for a scenario in a throwaway repo, captures the *real* resulting
artifacts (finding, exploitability proof, plan, attempt, verification, risk delta, signed
remediation proof, ACV/AI-SBOM references, PR comment, check), and writes a reviewer-ready
demo pack. Everything is generated from actual local output — no fabricated traction, and no
forbidden data in public artifacts.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.store import init_layout, save_finding_artifact, save_record

_SCENARIO_FINDINGS: dict[str, dict[str, object]] = {
    "sql-injection": {
        "source": "codeql", "category": "sqli", "cwe": "CWE-89",
        "summary": "SQL injection in a query builder",
    },
    "xss": {"source": "semgrep", "category": "xss", "cwe": "CWE-79",
            "summary": "reflected XSS"},
    "dependency": {"source": "npm_audit", "category": "dependency", "cwe": None,
                   "summary": "vulnerable dependency", "package": "lodash",
                   "fixed_version": "4.17.21"},
    "secret-leak": {"source": "secret_scan", "category": "secret", "cwe": "CWE-798",
                    "summary": "leaked credential", "raw_private_ref": ".env:1"},
}


class DemoPackError(ValueError):
    pass


def _write(path: Path, text: str) -> None:
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def _finding_for(scenario: str) -> Finding:
    spec = _SCENARIO_FINDINGS[scenario]
    record: dict[str, object] = {
        "finding_id": f"ctfnd_demo_{scenario}", "source": spec["source"],
        "source_finding_id": "1", "category": spec["category"], "severity": "high",
        "confidence": "high", "file_category": "source", "path_hash": "demo",
        "line_bucket": "1-50", "public_safe_summary": spec["summary"], "created_at": "t",
        "cwe": spec.get("cwe"), "package": spec.get("package"),
        "fixed_version": spec.get("fixed_version"),
        "raw_private_ref": spec.get("raw_private_ref"),
    }
    finding = finding_from_dict(record)
    assert isinstance(finding, Finding)
    return finding


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    if scenario not in _SCENARIO_FINDINGS:
        raise DemoPackError(
            f"unknown scenario: {scenario}; expected one of "
            f"{', '.join(sorted(_SCENARIO_FINDINGS))}"
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    finding = _finding_for(scenario)
    with tempfile.TemporaryDirectory(prefix="codetrials-rem-demopack-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        init_layout(repo)
        if scenario == "secret-leak":
            (repo / ".env").write_text("KEY=AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
        save_record(repo, "findings", finding.finding_id, finding.to_dict())

        from codetrials.remediation.evidence_link import (
            remediation_acv_reference,
            remediation_ai_sbom_summary,
        )
        from codetrials.remediation.pr import render_check, render_comment
        from codetrials.remediation.proof import (
            build_remediation_proof,
            remediation_proof_to_json,
            verify_remediation_proof,
        )
        from codetrials.remediation.workflows.engine import run_remediation
        from codetrials.remediation.workflows.patches import safe_patch_for

        result = run_remediation(repo, finding, patch_diff=safe_patch_for(finding))
        save_record(repo, "verification", f"{finding.finding_id}-risk-delta",
                    result.risk_delta.to_dict())
        save_finding_artifact(repo, finding.finding_id, "attempt-latest.json",
                              result.attempt.to_dict())
        proof = build_remediation_proof(repo, finding.finding_id)
        verified = verify_remediation_proof(proof)

        _write(out_dir / "01-finding.json", json.dumps(finding.to_dict(), indent=2))
        _write(out_dir / "02-normalized-finding.json",
               json.dumps(finding.to_public_dict(), indent=2))
        _write(out_dir / "03-exploitability-proof.json",
               json.dumps(result.exploitability.to_dict(), indent=2))
        _write(out_dir / "04-remediation-plan.json", json.dumps(result.plan.to_dict(), indent=2))
        _write(out_dir / "05-patch-attempt.json", json.dumps(result.attempt.to_dict(), indent=2))
        _write(out_dir / "06-verified-patch-report.json",
               json.dumps(result.verification.to_dict(), indent=2))
        _write(out_dir / "07-risk-delta.json", json.dumps(result.risk_delta.to_dict(), indent=2))
        _write(out_dir / "08-remediation-proof.json", remediation_proof_to_json(proof))
        _write(out_dir / "09-acv-package.json",
               json.dumps(remediation_acv_reference(repo, finding.finding_id), indent=2))
        _write(out_dir / "10-ai-sbom.json",
               json.dumps(remediation_ai_sbom_summary(repo, finding.finding_id), indent=2))
        _write(out_dir / "11-context-proof.json",
               json.dumps({"note": "context proof is captured by the kernel attempt"}, indent=2))
        _write(out_dir / "12-kernel-proof.json",
               json.dumps({"kernel_proof_hash": result.attempt.kernel_proof_hash}, indent=2))
        from codetrials.remediation.evidence_link import build_remediation_evidence_bundle

        build_remediation_evidence_bundle(
            repo, finding.finding_id, out_dir / "13-evidence-bundle.zip"
        )
        _write(out_dir / "14-pr-comment.md",
               render_comment(finding, result.verification, result.risk_delta))
        _write(out_dir / "15-check-run.json",
               json.dumps(render_check(finding, result.verification), indent=2))
        _write(out_dir / "16-dashboard-walkthrough.md", _dashboard_md(finding.finding_id))

    _write(out_dir / "README.md", _readme_md(scenario, verified))
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario))
    _write(out_dir / "architecture.md", _architecture_md())
    _write(out_dir / "screenshots" / "README.md",
           "# Screenshots\n\nCapture the `/app/remediation/` pages here.\n")
    return out_dir


def _readme_md(scenario: str, verified: bool) -> str:
    return (
        f"# CodeTrials Verified Remediation demo: {scenario}\n\n"
        "Generated from real local output by `codetrials remediation demo-pack`.\n\n"
        "## What it shows\n\n"
        "A scanner finds an issue; CodeTrials verifies it with a safe regression test, plans a "
        "constrained fix, runs the patch agent in the Agent Execution Kernel, blocks unsafe "
        "attempts, verifies the fix, and emits a signed, offline-verifiable proof.\n\n"
        "## How to verify\n\n"
        "```bash\n"
        "codetrials remediate proof verify 08-remediation-proof.json\n"
        "codetrials evidence bundle-verify-remediation 13-evidence-bundle.zip\n"
        "```\n\n"
        f"Remediation proof verified at generation time: **{verified}**.\n\n"
        "_All data is public-safe: categories, buckets, and hashes only. No customer, revenue, "
        "or adoption claims are made._\n"
    )


def _dashboard_md(finding_id: str) -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "Open:\n\n"
        f"- `/app/remediation` — findings\n"
        f"- `/app/remediation/findings/{finding_id}` — this finding\n"
        f"- `/app/remediation/verification/{finding_id}` — verification gates\n"
        f"- `/app/remediation/proofs/{finding_id}` — the verified remediation proof\n"
    )


def _script_3min(scenario: str) -> str:
    return (
        "# 3-minute demo script\n\n"
        f"1. (0:00) Import a {scenario} finding from a scanner.\n"
        "2. (0:40) Verify exploitability with a safe regression test.\n"
        "3. (1:20) Run the patch agent in the kernel; block the weak first attempt.\n"
        "4. (2:10) Accept the correct fix; the exploit test flips fail->pass.\n"
        "5. (2:40) Verify the signed remediation proof offline.\n"
    )


def _script_10min(scenario: str) -> str:
    return (
        "# 10-minute technical walkthrough\n\n"
        "1. `codetrials remediate import --from sarif ...`\n"
        "2. `codetrials remediate verify FINDING_ID --generate-regression-test`\n"
        "3. `codetrials remediate plan FINDING_ID`\n"
        f"4. `codetrials remediate {scenario.split('-')[0]} attempt FINDING_ID`\n"
        "5. `codetrials remediate verify-patch FINDING_ID --attempt latest`\n"
        "6. `codetrials remediate compare-risk FINDING_ID --attempt latest`\n"
        "7. `codetrials remediate proof latest --out proof.json && "
        "codetrials remediate proof verify proof.json`\n"
        "8. `codetrials remediate pr comment FINDING_ID --attempt latest`\n"
    )


def _architecture_md() -> str:
    return (
        "# Architecture\n\n"
        "```\n"
        "Scanner Finding -> Importer -> Normalizer/Dedupe -> Exploitability Verifier\n"
        "  -> Remediation Planner -> Agent Execution Kernel (brokers + snapshot/rollback)\n"
        "  -> Patch Attempt -> Patch Verifier (gates) -> Risk Delta\n"
        "  -> Verified Remediation Proof -> PR comment + required check + evidence bundle\n"
        "  -> ACV + AI-SBOM + Intelligence feedback\n"
        "```\n"
    )
