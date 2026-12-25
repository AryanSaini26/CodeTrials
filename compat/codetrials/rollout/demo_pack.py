"""Rollout demo pack generator.

Generates a polished, public-safe demo pack from real local pipeline output: numbered artifacts,
the executive report, executive summary, dashboard walkthrough, demo scripts, architecture notes,
and a README. Data is clearly labeled synthetic/local; no production/customer/revenue claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.rollout.evidence import CollectedEvidence, collect_evidence
from codetrials.rollout.github_artifacts import render_comment
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.proof import verify_rollout_proof
from codetrials.rollout.report import (
    build_executive_summary_markdown,
    build_report_html,
    build_report_markdown,
)

SCENARIOS: tuple[str, ...] = ("org-agent-rollout",)


class DemoPackError(ValueError):
    pass


def _load_fixture(repo_root: Path, name: str) -> object | None:
    path = repo_root / "fixtures" / "rollout" / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _org_evidence(repo_root: Path) -> CollectedEvidence:
    return collect_evidence(
        repo_root,
        pr_history=_load_fixture(repo_root, "pr-history.json"),
        release_history=_load_fixture(repo_root, "release-history.json"),
        incident_history=_load_fixture(repo_root, "incident-history.json"),
    )


def generate_demo_pack(scenario: str, out_dir: Path, *, repo_root: Path) -> Path:
    if scenario not in SCENARIOS:
        raise DemoPackError(f"unknown demo scenario: {scenario}")
    evidence = _org_evidence(repo_root)
    artifacts = run_pipeline(evidence, repo_root=repo_root, simulate_agent="claude-code",
                             simulate_team="backend")
    proof = build_proof(artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    def _write_json(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    _write_json("01-collected-evidence.json", artifacts.collected_evidence)
    _write_json("02-agent-census.json", artifacts.census)
    _write_json("03-adoption.json", artifacts.adoption)
    _write_json("04-retention.json", artifacts.retention)
    _write_json("05-cost-analysis.json", artifacts.cost)
    _write_json("06-value-proxies.json", artifacts.value)
    _write_json("07-review-burden.json", artifacts.review_burden)
    _write_json("08-risk-analysis.json", artifacts.risk)
    _write_json("09-governance-gaps.json", artifacts.governance_gaps)
    _write_json("10-policy-compliance.json", artifacts.policy_compliance)
    _write_json("11-portfolio-recommendation.json", artifacts.portfolio)
    _write_json("12-rollout-simulation.json", artifacts.simulation)
    _write_json("13-rollout-recommendations.json", artifacts.recommendations)
    _write_json("14-delegation-matrix.json", artifacts.delegation_matrix)
    _write_json("15-policy-update-plan.json", artifacts.policy_update_plan)
    _write_json("16-rollout-proof.json", proof.to_dict())
    (out_dir / "17-rollout-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    (out_dir / "18-executive-summary.md").write_text(
        build_executive_summary_markdown(artifacts, proof), encoding="utf-8")
    (out_dir / "rollout-report.md").write_text(
        build_report_markdown(artifacts, proof), encoding="utf-8")
    (out_dir / "rollout-pr-comment.md").write_text(
        render_comment(artifacts, proof), encoding="utf-8")

    verified = verify_rollout_proof(proof)
    (out_dir / "19-dashboard-walkthrough.md").write_text(
        _dashboard_walkthrough(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_script_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_script_10min(), encoding="utf-8")
    (out_dir / "architecture.md").write_text(_architecture(), encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nCapture the `/app/rollout/*` dashboard pages here.\n", encoding="utf-8")
    (out_dir / "README.md").write_text(_readme(proof.proof_id, verified), encoding="utf-8")
    return out_dir


def _readme(proof_id: str, verified: bool) -> str:
    return (
        "# CodeTrials AgentOps Rollout Intelligence — demo pack\n\n"
        "All data here is **synthetic and local**. No production, customer, or revenue data is "
        "included, and no agent is claimed best globally.\n\n"
        "This pack was generated from real local pipeline output over safe fixtures.\n\n"
        "## Contents\n\n"
        "- `01`-`15`: public-safe rollout artifacts (buckets and decisions only).\n"
        "- `16-rollout-proof.json`: signed rollout proof.\n"
        "- `17-rollout-report.html` / `18-executive-summary.md`: leadership-ready outputs.\n"
        "- `19-dashboard-walkthrough.md`, demo scripts, and `architecture.md`.\n\n"
        "## Verify\n\n```bash\ncodetrials rollout proof verify 16-rollout-proof.json\n```\n\n"
        f"Proof id `{proof_id}` verified at generation time: **{verified}**.\n"
    )


def _dashboard_walkthrough() -> str:
    pages = ["census", "adoption", "retention", "cost", "value", "review-burden", "risk",
             "policy-compliance", "governance-gaps", "portfolio", "simulations",
             "recommendations", "delegation-matrix", "proofs", "readiness"]
    lines = ["# Dashboard walkthrough", "", "Open the local dashboard and visit:", ""]
    lines += [f"- `/app/rollout/{page}`" for page in pages]
    lines += ["", "All pages show buckets and decisions only — no individual is ranked."]
    return "\n".join(lines) + "\n"


def _demo_script_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "1. `codetrials rollout collect --from-agentops .codetrials/agentops/`\n"
        "2. `codetrials rollout census build` and `codetrials rollout adoption`\n"
        "3. `codetrials rollout risk` and `codetrials rollout portfolio recommend`\n"
        "4. `codetrials rollout report --out rollout-report.html`\n"
        "5. `codetrials rollout proof verify .codetrials/rollout/latest/rollout-proof.json`\n\n"
        "Talking point: which agents to expand, restrict, or gate — with a signed proof.\n"
    )


def _demo_script_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full pipeline: collect evidence → census → adoption/retention → cost/value/"
        "review-burden → risk/policy-compliance/governance-gaps → portfolio → simulate → "
        "recommend → delegation-matrix → policy-update → proof → executive report.\n\n"
        "Emphasize: local-first, aggregate-only, no individual ranking, honest limitations, and a "
        "verifiable proof.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "Rollout Intelligence is a thin layer above AgentOps. It reads public-safe AgentOps "
        "records and PR/release/incident history, aggregates them into bucketed evidence rows, and "
        "derives census, adoption, retention, cost, value, review-burden, risk, policy-compliance, "
        "governance-gap, portfolio, simulation, and recommendation artifacts. Everything is signed "
        "into a rollout proof. No coding agent, analytics platform, or SaaS is built here.\n"
    )
