"""Gateway demo pack generator (Phase 31).

Generates a polished, public-safe demo pack from real local pipeline output: numbered artifacts, the
report, a PR comment, a check run, a dashboard walkthrough, demo scripts, and a README. Data is
clearly labeled synthetic/local; no production/customer/revenue claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.gateway.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.gateway.github_artifacts import render_check, render_pr_comment
from codetrials.gateway.pipeline import build_proof
from codetrials.gateway.proof import verify_gateway_proof
from codetrials.gateway.report import build_report_html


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

    _write_json("01-agents.json", artifacts.agent)
    _write_json("02-tools.json", artifacts.tool)
    _write_json("03-servers.json", {"note": "servers registered separately in this fixture"})
    _write_json("04-attestations.json", artifacts.attestation)
    _write_json("05-permissions.json", artifacts.permissions)
    (out_dir / "06-gateway-policy.yaml").write_text(_policy_yaml(artifacts.policy),
                                                    encoding="utf-8")
    _write_json("07-gateway-context.json", artifacts.context)
    _write_json("08-credential-plan.json", artifacts.credential_plan)
    _write_json("09-credential-lease.json", artifacts.credential_lease)
    safe_decision = (artifacts.call_decision if scenario == "safe-github-pr-create"
                     else _safe_decision())
    _write_json("10-safe-call-decision.json", safe_decision)
    _write_json("11-blocked-call-decision.json", artifacts.call_decision)
    _write_json("12-dataflow.json", artifacts.dataflow)
    _write_json("13-approval-request.json", artifacts.approval)
    _write_json("14-quarantine.json", artifacts.quarantine)
    _write_json("15-kill-event.json", artifacts.kill_event)
    _write_json("16-gateway-evidence.json", artifacts.evidence)
    _write_json("17-gateway-proof.json", proof.to_dict())
    (out_dir / "18-gateway-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    (out_dir / "19-pr-comment.md").write_text(
        render_pr_comment(artifacts, proof), encoding="utf-8")
    _write_json("20-check-run.json", render_check(artifacts, proof))
    (out_dir / "21-dashboard-walkthrough.md").write_text(_walkthrough(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    (out_dir / "architecture.md").write_text(_architecture(), encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nCapture the `/app/gateway/*` dashboard pages here.\n", encoding="utf-8")

    verified = verify_gateway_proof(proof)
    (out_dir / "README.md").write_text(_readme(proof.proof_id, verified), encoding="utf-8")
    return out_dir


def _policy_yaml(policy: dict[str, object]) -> str:
    import yaml

    return yaml.safe_dump(policy, sort_keys=True)


def _safe_decision() -> dict[str, object]:
    fixture = build_demo_fixture("safe-github-pr-create")
    return fixture.artifacts.call_decision


def _readme(proof_id: str, verified: bool) -> str:
    return (
        "# CodeTrials Agent Access Gateway — demo pack\n\n"
        "All data here is **synthetic and local**. No production, customer, or revenue data is "
        "included; no real tool access is granted, no real agent is run, and secret values are "
        "never generated or stored.\n\n"
        "Generated from real local pipeline output over safe fixtures.\n\n"
        "## Verify\n\n```bash\ncodetrials gateway proof verify 17-gateway-proof.json\n```\n\n"
        f"Gateway proof id `{proof_id}` verified at generation time: **{verified}**.\n"
    )


def _walkthrough() -> str:
    pages = ["agents", "tools", "servers", "attestations", "permissions", "policies",
             "credentials", "calls", "dataflows", "approvals", "quarantines", "sessions",
             "proofs", "metrics", "readiness"]
    lines = ["# Dashboard walkthrough", "", "Open the local dashboard and visit:", ""]
    lines += [f"- `/app/gateway/{page}`" for page in pages]
    lines += ["", "All pages show categories, labels, and decisions only — no secrets or raw data."]
    return "\n".join(lines) + "\n"


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "1. `codetrials gateway agents register claude-code`\n"
        "2. `codetrials gateway tools register --from-fixture "
        "fixtures/gateway/tools/github-mcp.json`\n"
        "3. `codetrials gateway call evaluate --from-fixture "
        "fixtures/gateway/calls/safe-github-pr-create.json` (allowed)\n"
        "4. `codetrials gateway call evaluate --from-fixture "
        "fixtures/gateway/calls/secret-to-network.json` (blocked)\n"
        "5. `codetrials gateway proof latest` and `codetrials gateway proof verify ...`\n\n"
        "Talking point: a secret-to-network exfiltration attempt blocked, proven, and signed.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow: agent identity -> tool registration -> attestation -> permissions -> "
        "policy -> context -> credential plan/lease -> safe call (allow) -> risky call (dataflow "
        "block) -> quarantine -> kill -> evidence -> proof -> report.\n\n"
        "Emphasize: fixture-first, confirm-gated quarantine/kill, no auto-grant of real access, no "
        "secret values, honest limitations, and a verifiable proof.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "The Agent Access Gateway is a runtime control point above AgentOps, WorkGraph, "
        "Skillchain, Runtime, Kernel, Context Firewall, Release Assurance, Incident Forensics, and "
        "the Intelligence Network. It verifies agent identity and tool attestation, evaluates "
        "policy over a task context, brokers scoped fixture credentials, labels data, enforces "
        "data-flow rules, and can quarantine tools or kill sessions — emitting signed evidence. No "
        "coding agent, "
        "identity provider, secrets manager, or full API gateway is built here.\n"
    )
