"""AgentOps demo pack generator.

Runs the full AgentOps pipeline from local fixtures and writes a polished, honest, public-safe demo
pack: numbered artifacts (01-18), demo scripts, architecture notes, and a proof-verification README.
All output is real local output — demo data is labeled as such and no production/customer claims are
made.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.benchmark import build_manifest, run_benchmark
from codetrials.agentops.classify import classify_task
from codetrials.agentops.github_artifacts import render_check, render_comment
from codetrials.agentops.intervention import build_intervention
from codetrials.agentops.mine import mine_from_github_fixture, task_from_issue_fixture
from codetrials.agentops.monitor import evaluate_monitor
from codetrials.agentops.normalize import normalize_benchmark
from codetrials.agentops.proof import build_agentops_proof, verify_agentops_proof
from codetrials.agentops.report import ReportContext, build_report_html
from codetrials.agentops.router import route_task
from codetrials.agentops.routing_policy import compile_policy, policy_to_yaml
from codetrials.agentops.shadow import shadow_decision
from codetrials.agentops.traces import extract_prefix_features, ingest_trace, summarize_trace
from codetrials.agentops.trust import build_trust_model

SCENARIOS: tuple[str, ...] = (
    "trust-router-early-warning",
)

_AGENTS = ("fixture-good", "fixture-risky", "cursor", "codex", "claude-code")


class DemoPackError(RuntimeError):
    pass


def _fixtures(repo_root: Path) -> Path:
    base = repo_root / "fixtures" / "agentops"
    if not base.is_dir():
        raise DemoPackError(f"AgentOps fixtures not found under {base}")
    return base


def generate_demo_pack(
    scenario: str, out_dir: Path, *, repo_root: Path | None = None
) -> Path:
    if scenario not in SCENARIOS:
        raise DemoPackError(f"unknown demo scenario: {scenario}")
    root = repo_root or Path(__file__).resolve().parents[3]
    fixtures = _fixtures(root)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    def _json(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def _text(name: str, content: str) -> None:
        (out_dir / name).write_text(content, encoding="utf-8")

    # 1-2: mine + classify.
    mined = mine_from_github_fixture(fixtures / "github-history.json")
    classified = [classify_task(task) for task in mined]
    _json("01-tasks.json", {"tasks": [t.to_dict() for t in mined]})
    _json("02-classified-tasks.json", {"tasks": [t.to_dict() for t in classified]})

    # 3: agents.
    _json("03-agents.json", {"agents": list(_AGENTS)})

    # 4-5: benchmark manifest + normalized results.
    manifest = build_manifest([t.to_dict() for t in classified],
                              ("fixture-good", "fixture-risky"), attempts=3)
    _json("04-benchmark-manifest.json", manifest.to_dict())
    results = normalize_benchmark(run_benchmark(manifest))
    _json("05-benchmark-results.json", results.to_dict())

    # 6: trust model.
    model = build_trust_model(results, repo_ref_hash="demo")
    _json("06-trust-model.json", model.to_dict())

    # 7: routing policy.
    policy = compile_policy(model)
    _text("07-routing-policy.yaml", policy_to_yaml(policy))

    # 8: route a new issue.
    issue_task = task_from_issue_fixture(fixtures / "issues" / "backend-validation-bug.json")
    decision = route_task(issue_task, policy, trust_model=model)
    _json("08-routing-decision.json", decision.to_dict())

    # 9: shadow mode.
    shadow = shadow_decision(fixtures / "prs" / "claude-backend-bugfix.json", policy,
                             trust_model=model)
    _json("09-shadow-decision.json", shadow.to_dict())

    # 10-11: trace summary + prefix features (risky session).
    session = ingest_trace(fixtures / "sessions" / "risky-ci-touch-session.json")
    _json("10-trace-summary.json", summarize_trace(session))
    features = extract_prefix_features(session)
    _json("11-prefix-features.json", features.to_dict())

    # 12-13: monitor + intervention.
    monitor = evaluate_monitor(features, mode="enforce")
    _json("12-monitor-result.json", monitor.to_dict())
    intervention = build_intervention(monitor)
    _json("13-intervention.json", intervention.to_dict())

    # 14: proof.
    proof = build_agentops_proof(
        task={"tasks": [t.to_dict() for t in mined]},
        classified_task={"tasks": [t.to_dict() for t in classified]},
        benchmark=results.to_dict(), trust_model=model.to_dict(),
        routing_policy=policy_to_yaml(policy), routing_decision=decision.to_dict(),
        trace_features=features.to_dict(), monitor_result=monitor.to_dict(),
        intervention=intervention.to_dict())
    _json("14-agentops-proof.json", proof.to_dict())

    # 15: report.
    ctx = ReportContext(
        trust_model=model.to_dict(), routing_decision=decision.to_dict(),
        shadow_decision=shadow.to_dict(), monitor_result=monitor.to_dict(),
        intervention=intervention.to_dict(), proof=proof.to_dict(),
        benchmark_results=results.to_dict())
    _text("15-agentops-report.html", build_report_html(ctx))

    # 16-17: GitHub artifacts.
    _text("16-pr-comment.md", render_comment(
        monitor=monitor.to_dict(), intervention=intervention.to_dict(),
        routing=decision.to_dict(), shadow=shadow.to_dict()))
    _json("17-check-run.json", render_check(
        monitor=monitor.to_dict(), intervention=intervention.to_dict()))

    # 18 + scripts + docs.
    _text("18-dashboard-walkthrough.md", _dashboard_walkthrough())
    _text("demo-script-3min.md", _demo_3min())
    _text("demo-script-10min.md", _demo_10min())
    _text("architecture.md", _architecture())
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nAdd dashboard screenshots here (optional). "
        "Public-safe images only.\n", encoding="utf-8")

    verified = verify_agentops_proof(proof)
    _text("README.md", _readme(decision.decision, monitor.decision, verified))
    return out_dir


def _readme(routing_decision: str, monitor_decision: str, verified: bool) -> str:
    return (
        "# CodeTrials AgentOps demo pack\n\n"
        "This pack is real local output from the AgentOps pipeline on fixture data. It shows how "
        "CodeTrials decides which AI coding agent to trust for a task, applies guardrails, "
        "monitors the run, and intervenes before risky work becomes a bad PR.\n\n"
        f"- Routing decision: `{routing_decision}`\n"
        f"- Monitor decision: `{monitor_decision}`\n"
        f"- Proof verified: **{verified}**\n\n"
        "## Verify the proof\n\n"
        "```bash\ncodetrials agentops proof verify 14-agentops-proof.json\n```\n\n"
        "All artifacts are public-safe: categories, buckets, decisions, reason codes, hashes, and "
        "signatures only. Demo data — no production, customer, or revenue claims.\n"
    )


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. `/app/agentops` — overview.\n"
        "2. `/app/agentops/trust` — the repo-specific trust matrix.\n"
        "3. `/app/agentops/routing` — the latest routing decision.\n"
        "4. `/app/agentops/monitor` — early-warning signals.\n"
        "5. `/app/agentops/proofs` — proof verification.\n"
    )


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "1. Show classified tasks (02).\n2. Show the trust matrix (06).\n"
        "3. Route the backend bugfix issue (08).\n4. Show the early-warning pause (12).\n"
        "5. Verify the proof (14).\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full pipeline 01-17: mine, classify, benchmark, trust, routing policy, route, "
        "shadow, trace, prefix features, monitor, intervention, proof, report, and GitHub "
        "artifacts. Emphasize local-first, evidence-bounded trust, early-warning before a bad PR, "
        "and verifiable proof. No auto-run, no auto-merge, no auto-rollback.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "AgentOps sits above the existing CodeTrials systems (task mining, agent execution, "
        "traces, policy gates, PR Firewall, Execution Kernel, Context Firewall, Release Assurance, "
        "Incident Forensics, Intelligence). It reuses them as guardrail profiles and evidence "
        "sources; it does not reimplement them. The pipeline is: mine -> classify -> benchmark -> "
        "trust -> routing policy -> route -> shadow -> monitor -> intervention -> proof -> "
        "report.\n"
    )
