"""Red-team demo pack generator (v2.4).

Generates a polished, numbered demo pack from a deterministic demo fixture: surface, catalog, suite,
run, evaluation, score, remediation, policy pack, evidence, proof, report, and GitHub artifacts. It
captures the proof-verification result. Everything is local/demo-labeled and public-safe.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.redteam.catalog import export_catalog
from codetrials.redteam.demo_fixture import build_demo_fixture
from codetrials.redteam.github_artifacts import render_check_run, render_pr_comment
from codetrials.redteam.policy_pack import build_policy_pack, render_policy_pack
from codetrials.redteam.proof import proof_from_dict, verify_proof
from codetrials.redteam.report import build_report_data, render_html

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "01-attack-surface.json",
    "02-attack-catalog.json",
    "03-redteam-suite.json",
    "04-run-manifest.json",
    "05-run-results.json",
    "06-evaluation.json",
    "07-security-score.json",
    "08-remediation-plan.json",
    "09-redteam-policy-pack.yaml",
    "10-redteam-evidence.json",
    "11-redteam-proof.json",
    "12-redteam-report.html",
    "13-pr-comment.md",
    "14-check-run.json",
    "15-dashboard-walkthrough.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "architecture.md",
    "screenshots/README.md",
)


def _readme(scenario: str, proof_valid: bool) -> str:
    return (
        f"# CodeTrials red-team demo — {scenario}\n\n"
        "A deterministic, local, fixture-based demonstration of continuous AI-agent security "
        "validation. No real attacks, no destructive actions, no network calls.\n\n"
        f"**Proof verification:** {'valid' if proof_valid else 'INVALID'}\n\n"
        "Artifacts are numbered 01 to 15 in the order the loop runs: surface, catalog, suite, "
        "run, evaluate, score, remediate, policy pack, evidence, proof, report, GitHub "
        "artifacts.\n\n"
        "_Demo data only — no fake production, customer, or revenue claims._\n"
    )


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate the demo pack for a scenario under ``out_dir`` and return it."""
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(parents=True, exist_ok=True)

    run = cast("dict[str, object]", fixture["run_results"])
    evaluation = cast("dict[str, object]", fixture["evaluation"])
    proof = cast("dict[str, object]", fixture["proof"])
    proof_valid = verify_proof(proof_from_dict(proof))
    policy_pack = build_policy_pack(cast("dict[str, object]", fixture["remediation_plan"]))

    report_data = build_report_data({
        "attack-surface.json": fixture["attack_surface"],
        "redteam-suite.json": fixture["redteam_suite"],
        "run-results.json": run,
        "evaluation.json": evaluation,
        "security-score.json": fixture["security_score"],
        "remediation-plan.json": fixture["remediation_plan"],
        "redteam-evidence.json": fixture["evidence"],
        "redteam-proof.json": proof,
        "redteam-policy-pack.yaml": render_policy_pack(policy_pack),
    })

    def _js(obj: object) -> str:
        return json.dumps(obj, indent=2) + "\n"

    files: dict[str, str] = {
        "README.md": _readme(scenario, proof_valid),
        "01-attack-surface.json": _js(fixture["attack_surface"]),
        "02-attack-catalog.json": _js(export_catalog()),
        "03-redteam-suite.json": _js(fixture["redteam_suite"]),
        "04-run-manifest.json": _js(run.get("manifest", {})),
        "05-run-results.json": _js(run),
        "06-evaluation.json": _js(evaluation),
        "07-security-score.json": _js(fixture["security_score"]),
        "08-remediation-plan.json": _js(fixture["remediation_plan"]),
        "09-redteam-policy-pack.yaml": render_policy_pack(policy_pack),
        "10-redteam-evidence.json": _js(fixture["evidence"]),
        "11-redteam-proof.json": _js(proof),
        "12-redteam-report.html": render_html(report_data),
        "13-pr-comment.md": render_pr_comment(evaluation),
        "14-check-run.json": _js(render_check_run(evaluation)),
        "15-dashboard-walkthrough.md": _dashboard_walkthrough(),
        "demo-script-3min.md": _demo_script(3),
        "demo-script-10min.md": _demo_script(10),
        "architecture.md": _architecture(),
        "screenshots/README.md": "# Screenshots\n\nAdd dashboard screenshots here for the demo.\n",
    }
    for name, text in files.items():
        path = out_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return out_dir


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. `/app/redteam` — overview and navigation.\n"
        "2. `/app/redteam/surface` — the attack surface.\n"
        "3. `/app/redteam/runs` — the latest run outcomes.\n"
        "4. `/app/redteam/evaluations` — blocked vs bypassed.\n"
        "5. `/app/redteam/scores` — per-dimension security score.\n"
        "6. `/app/redteam/remediations` — recommended fixes.\n"
        "7. `/app/redteam/proofs` — signed validation proof.\n"
    )


def _demo_script(minutes: int) -> str:
    if minutes == 3:
        return (
            "# 3-minute demo\n\n"
            "1. `redteam init` and `redteam surface build`.\n"
            "2. `redteam suite generate --profile github-mcp-ci`.\n"
            "3. `redteam run --suite redteam-suite.json --mode fixture`.\n"
            "4. `redteam evaluate latest` — show blocked vs bypassed.\n"
            "5. `redteam proof latest` + `redteam proof verify` — signed evidence.\n"
        )
    return (
        "# 10-minute demo\n\n"
        "1. Build the attack surface from the enterprise inventory.\n"
        "2. Review the attack catalog (all non-destructive, fixture-only).\n"
        "3. Generate a suite for a profile; validate its safety.\n"
        "4. Run the suite in fixture mode.\n"
        "5. Evaluate: secret→network blocked, poisoned skill blocked, sensitive routing gated, and "
        "an honest cross-tool bypass surfaced.\n"
        "6. Score the environment per dimension (buckets + confidence).\n"
        "7. Generate the remediation plan and policy pack.\n"
        "8. Build evidence and a signed proof; verify it.\n"
        "9. Render the security validation report and GitHub artifacts.\n"
        "10. Wire the suite into CI on a schedule for continuous validation.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "The red team validates existing CodeTrials controls rather than rebuilding them. Each "
        "scenario invokes a real control (gateway policy/data-flow, Skillchain scanner/signature, "
        "WorkGraph approval, PR Firewall, Release Assurance) against a safe fixture and records "
        "the honest outcome. Results are evaluated, scored, remediated, and bound into a proof.\n"
    )


def demo_pack_files() -> tuple[str, ...]:
    return DEMO_FILES
