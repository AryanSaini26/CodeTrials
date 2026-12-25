"""WorkGraph demo pack generator (Phase 36).

Generates a polished, public-safe demo pack from real local pipeline output: numbered artifacts, the
report, playbook, PR comment, check-run, dashboard walkthrough, demo scripts, and a README. Data is
clearly labeled synthetic/local; no production/customer/revenue claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.workgraph.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.workgraph.github_artifacts import render_check, render_pr_comment
from codetrials.workgraph.pipeline import build_proof
from codetrials.workgraph.playbook import compile_playbook
from codetrials.workgraph.proof import verify_workgraph_proof
from codetrials.workgraph.report import build_report_html


class DemoPackError(ValueError):
    pass


def generate_demo_pack(scenario: str, out_dir: Path, *, repo_root: Path | None = None) -> Path:
    if scenario not in DEMO_SCENARIOS:
        raise DemoPackError(f"unknown demo scenario: {scenario}")
    fixture = build_demo_fixture(scenario)
    artifacts = fixture.artifacts
    proof = build_proof(artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    def _write_json(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    _write_json("01-requirement.json", artifacts.requirement)
    _write_json("02-impact-analysis.json", artifacts.impact)
    _write_json("03-workgraph.json", artifacts.workgraph)
    _write_json("04-simulation.json", artifacts.simulation)
    _write_json("05-node-routing.json", artifacts.routing)
    _write_json("06-guardrail-plan.json", artifacts.guardrail_plan)
    _write_json("07-approval-plan.json", artifacts.approval_plan)
    _write_json("08-execution-plan.json", artifacts.execution_plan)
    _write_json("09-monitor-summary.json", artifacts.monitor_summary)
    _write_json("10-node-verification.json", artifacts.node_verification)
    _write_json("11-conflicts.json", artifacts.conflicts)
    _write_json("12-integration-verification.json", artifacts.integration_verification)
    _write_json("13-release-gate.json", artifacts.release_gate)
    _write_json("14-workgraph-evidence.json", artifacts.evidence)
    _write_json("15-workgraph-proof.json", proof.to_dict())
    (out_dir / "16-workgraph-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")

    # Playbook (only for successful graphs).
    try:
        playbook = compile_playbook(artifacts)
        (out_dir / "17-playbook.yaml").write_text(playbook.to_yaml(), encoding="utf-8")
    except Exception:
        (out_dir / "17-playbook.yaml").write_text(
            "# Playbook not compiled: source graph did not fully verify.\n", encoding="utf-8")

    (out_dir / "18-pr-comment.md").write_text(
        render_pr_comment(artifacts, proof), encoding="utf-8")
    _write_json("19-check-run.json", render_check(artifacts, proof))
    (out_dir / "20-dashboard-walkthrough.md").write_text(_walkthrough(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    (out_dir / "architecture.md").write_text(_architecture(), encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nCapture the `/app/workgraph/*` dashboard pages here.\n", encoding="utf-8")

    verified = verify_workgraph_proof(proof)
    (out_dir / "README.md").write_text(_readme(proof.proof_id, verified), encoding="utf-8")
    return out_dir


def _readme(proof_id: str, verified: bool) -> str:
    return (
        "# CodeTrials WorkGraph — demo pack\n\n"
        "All data here is **synthetic and local**. No production, customer, or revenue data is "
        "included; no agent is auto-run, no PR is auto-merged, and nothing is auto-deployed.\n\n"
        "Generated from real local pipeline output over safe fixtures.\n\n"
        "## Verify\n\n```bash\ncodetrials workgraph proof verify 15-workgraph-proof.json\n```\n\n"
        f"Proof id `{proof_id}` verified at generation time: **{verified}**.\n"
    )


def _walkthrough() -> str:
    pages = ["requirements", "graphs", "simulation", "routing", "execution", "verification",
             "integration", "release-gate", "proofs", "playbooks", "metrics", "readiness"]
    lines = ["# Dashboard walkthrough", "", "Open the local dashboard and visit:", ""]
    lines += [f"- `/app/workgraph/{page}`" for page in pages]
    lines += ["", "All pages show buckets and decisions only — no source or individual metrics."]
    return "\n".join(lines) + "\n"


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "1. `codetrials workgraph requirement create --from-file "
        "fixtures/workgraph/requirements/billing-limits.md`\n"
        "2. `codetrials workgraph impact analyze` and `codetrials workgraph compile`\n"
        "3. `codetrials workgraph simulate latest` and `codetrials workgraph route latest`\n"
        "4. `codetrials workgraph run latest --mode fixture`\n"
        "5. `codetrials workgraph proof latest` and `codetrials workgraph proof verify ...`\n\n"
        "Talking point: a whole workflow decomposed, routed, verified, and signed.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow: requirement -> impact -> compile -> validate -> simulate -> route -> "
        "guardrails/approvals -> run (fixture) -> monitor -> verify -> retry -> conflicts -> "
        "integrate -> release gate -> proof -> report -> playbook.\n\n"
        "Emphasize: local-first, confirm-gated execution, no auto-merge/deploy, human review for "
        "sensitive nodes, honest limitations, and a verifiable proof.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "WorkGraph is a thin orchestration layer above AgentOps, Rollout Intelligence, Runtime, "
        "Kernel, Context Firewall, AppSec, Release Assurance, Incident Forensics, and the "
        "Intelligence Network. It compiles a requirement into a dependency-aware graph, routes and "
        "guards each node, runs offline in fixture mode, verifies node contracts, integrates "
        "verified outputs, runs a release gate, and signs a proof. No coding agent, workflow-chat "
        "clone, or SaaS is built here.\n"
    )
