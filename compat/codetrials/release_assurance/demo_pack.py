"""Polished, honest AI Release Assurance demo pack generator.

Runs the full release decision pipeline for a scenario in a throwaway repo, captures the *real*
resulting artifacts (candidate, evidence, risk profile, blast radius, plan, gate result, monitor
pack, signed attestation, telemetry summary, outcome, rollback plan, compliance, evidence
bundle, PR comment, check run), and writes a reviewer-ready demo pack. Everything is generated
from actual local output — no fabricated production figures, no forbidden data.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

SCENARIOS: tuple[str, ...] = (
    "ai-payment-regression", "ai-auth-approval", "post-release-security-regression", "safe-docs",
)


class DemoPackError(ValueError):
    pass


def _write(path: Path, text: str) -> None:
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    if scenario not in SCENARIOS:
        raise DemoPackError(
            f"unknown scenario: {scenario}; expected one of {', '.join(SCENARIOS)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)
    (out_dir / "07-monitor-pack").mkdir(exist_ok=True)

    from codetrials.release_assurance.attestation import (
        attestation_to_json,
        build_release_attestation,
        verify_release_attestation,
    )
    from codetrials.release_assurance.blast_radius import build_blast_radius
    from codetrials.release_assurance.collect import collect_from_payload, pr_header
    from codetrials.release_assurance.compliance import compliance_report_html, map_compliance
    from codetrials.release_assurance.demo_repo import build_demo_fixture
    from codetrials.release_assurance.evidence import build_release_evidence_bundle
    from codetrials.release_assurance.gate import evaluate_gate
    from codetrials.release_assurance.model import build_candidate
    from codetrials.release_assurance.monitor_pack import build_monitor_pack, write_monitor_pack
    from codetrials.release_assurance.outcome import evaluate_outcome
    from codetrials.release_assurance.plan import build_plan
    from codetrials.release_assurance.policy import compile_policy
    from codetrials.release_assurance.pr import render_check, render_comment
    from codetrials.release_assurance.risk_profile import build_risk_profile
    from codetrials.release_assurance.rollback import build_rollback_plan
    from codetrials.release_assurance.service_map import build_service_map
    from codetrials.release_assurance.store import init_layout, latest_dir, save_latest
    from codetrials.release_assurance.telemetry import parse_telemetry

    fixture = build_demo_fixture(scenario)
    header = pr_header(fixture)
    telemetry_name = str(fixture.get("telemetry", ""))

    with tempfile.TemporaryDirectory(prefix="codetrials-release-demopack-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        init_layout(repo)
        context = collect_from_payload(fixture)
        candidate = build_candidate(header, context.context_hash, "repo")
        blast = build_blast_radius(header, build_service_map(header).to_dict())
        profile = build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())
        plan = build_plan(profile.to_dict(), compile_policy(repo))
        monitor_pack = build_monitor_pack(candidate.to_dict(), blast.to_dict(), plan.to_dict())
        write_monitor_pack(monitor_pack, latest_dir(repo) / "monitor-pack")
        write_monitor_pack(monitor_pack, out_dir / "07-monitor-pack")

        rollback = build_rollback_plan(candidate.to_dict(), header, {})
        gate = evaluate_gate(
            candidate.to_dict(), context.to_dict(), profile.to_dict(), plan.to_dict(),
            mode="enforce", monitor_pack_present=True, rollback_plan_present=True,
            rollback_available=bool(header.get("rollback_available")))

        telemetry_summary: dict[str, object] = {}
        outcome_dict: dict[str, object] = {}
        if telemetry_name:
            tel_path = (Path(__file__).resolve().parents[3] / "fixtures" / "releases" /
                        "telemetry" / f"{telemetry_name}.json")
            if tel_path.is_file():
                telemetry_summary = parse_telemetry(json.loads(
                    tel_path.read_text(encoding="utf-8"))).to_dict()
                outcome_dict = evaluate_outcome(
                    telemetry_summary, candidate_id=candidate.release_candidate_id).to_dict()

        rollback_for_attest = rollback.to_dict() if outcome_dict.get(
            "rollback_required") else None
        attestation = build_release_attestation(
            candidate=candidate.to_dict(), evidence=context.to_dict(),
            risk_profile=profile.to_dict(), blast_radius=blast.to_dict(),
            plan=plan.to_dict(), gate_result=gate.to_dict(),
            monitor_pack=monitor_pack.manifest(), outcome=outcome_dict or None,
            rollback_plan=rollback_for_attest)
        verified = verify_release_attestation(attestation)

        # Persist artifacts so the evidence bundle can be built from the store.
        save_latest(repo, "release-candidate.json", candidate.to_dict())
        save_latest(repo, "collected-evidence.json", context.to_dict())
        save_latest(repo, "risk-profile.json", profile.to_dict())
        save_latest(repo, "blast-radius.json", blast.to_dict())
        save_latest(repo, "release-plan.json", plan.to_dict())
        save_latest(repo, "gate-result.json", gate.to_dict())
        save_latest(repo, "rollback-plan.json", rollback.to_dict())
        if telemetry_summary:
            save_latest(repo, "telemetry-summary.json", telemetry_summary)
        if outcome_dict:
            save_latest(repo, "outcome.json", outcome_dict)
        save_latest(repo, "release-attestation.json", attestation.to_dict())

        _write(out_dir / "01-release-candidate.json", json.dumps(candidate.to_dict(), indent=2))
        _write(out_dir / "02-collected-evidence.json", json.dumps(context.to_dict(), indent=2))
        _write(out_dir / "03-risk-profile.json", json.dumps(profile.to_dict(), indent=2))
        _write(out_dir / "04-blast-radius.json", json.dumps(blast.to_dict(), indent=2))
        _write(out_dir / "05-release-plan.json", json.dumps(plan.to_dict(), indent=2))
        _write(out_dir / "06-gate-result.json", json.dumps(gate.to_dict(), indent=2))
        _write(out_dir / "08-release-attestation.json", attestation_to_json(attestation))
        _write(out_dir / "09-telemetry-summary.json", json.dumps(telemetry_summary, indent=2))
        _write(out_dir / "10-release-outcome.json", json.dumps(outcome_dict, indent=2))
        _write(out_dir / "11-rollback-plan.json", json.dumps(rollback.to_dict(), indent=2))
        _write(out_dir / "12-compliance-evidence.html",
               compliance_report_html(map_compliance("ssdf", context.to_dict())))
        build_release_evidence_bundle(repo, out_dir / "13-release-evidence-bundle.zip")
        _write(out_dir / "14-pr-comment.md",
               render_comment(gate.to_dict(), plan.to_dict(), list(monitor_pack.monitors)))
        _write(out_dir / "15-check-run.json", json.dumps(render_check(gate.to_dict()), indent=2))
        _write(out_dir / "16-dashboard-walkthrough.md",
               _dashboard_md(candidate.release_candidate_id))

    _write(out_dir / "README.md", _readme_md(scenario, gate.decision, verified))
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario))
    _write(out_dir / "architecture.md", _architecture_md())
    _write(out_dir / "screenshots" / "README.md",
           "# Screenshots\n\nCapture the `/app/release-assurance/` pages here.\n")
    return out_dir


def _readme_md(scenario: str, decision: str, verified: bool) -> str:
    return (
        f"# CodeTrials AI Release Assurance demo: {scenario}\n\n"
        "Generated from real local output by `codetrials release-assurance demo-pack`.\n\n"
        "## What it shows\n\n"
        "An AI agent opens a PR; CodeTrials collects the pre-merge evidence, profiles release "
        "risk and blast radius, generates a release plan and monitor pack, evaluates the gate, "
        "signs a release attestation, replays post-release telemetry, evaluates the outcome, and "
        "generates a rollback plan — proving or rolling back the result.\n\n"
        f"Gate decision: **{decision}**.\n\n"
        "## How to verify\n\n"
        "```bash\n"
        "codetrials release-assurance attest-verify 08-release-attestation.json\n"
        "codetrials release-assurance evidence-bundle-verify 13-release-evidence-bundle.zip\n"
        "```\n\n"
        f"Release attestation verified at generation time: **{verified}**.\n\n"
        "_All data is public-safe: categories, buckets, decisions, reason codes, hashes, and "
        "signatures only. No production, customer, or revenue claims are made._\n"
    )


def _dashboard_md(candidate_id: str) -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "Open:\n\n"
        "- `/app/release-assurance` — overview\n"
        "- `/app/release-assurance/risk` — risk profile\n"
        "- `/app/release-assurance/gates` — gate decision\n"
        "- `/app/release-assurance/outcomes` — post-release outcome\n"
        "- `/app/release-assurance/attestations` — signed attestation verification\n"
        f"- candidate: {candidate_id}\n"
    )


def _script_3min(scenario: str) -> str:
    return (
        "# 3-minute demo script\n\n"
        f"1. (0:00) Collect pre-merge evidence for the {scenario} PR.\n"
        "2. (0:40) Show the release risk profile and blast radius.\n"
        "3. (1:20) Generate the canary plan + monitor pack; evaluate the gate.\n"
        "4. (2:00) Replay post-release telemetry; show the outcome and rollback plan.\n"
        "5. (2:40) Verify the signed release attestation offline.\n"
    )


def _script_10min(scenario: str) -> str:
    return (
        "# 10-minute technical walkthrough\n\n"
        "1. `codetrials release-assurance collect --from-pr-fixture <fixture>.json`\n"
        "2. `codetrials release-assurance risk-profile latest`\n"
        "3. `codetrials release-assurance blast-radius latest`\n"
        "4. `codetrials release-assurance plan latest --strategy canary`\n"
        "5. `codetrials release-assurance monitor-pack latest`\n"
        "6. `codetrials release-assurance gate latest --mode enforce`\n"
        "7. `codetrials release-assurance attest latest --out a.json && "
        "codetrials release-assurance attest-verify a.json`\n"
        f"8. `codetrials release-assurance telemetry replay --fixture <{scenario}>.json`\n"
        "9. `codetrials release-assurance outcome latest`\n"
        "10. `codetrials release-assurance rollback-plan latest`\n"
    )


def _architecture_md() -> str:
    return (
        "# Architecture\n\n"
        "```\n"
        "AI PR -> Evidence Collector -> Risk Profiler -> Blast Radius -> Release Plan\n"
        "  -> Monitor Pack -> Release Gate -> Signed Attestation -> Evidence Bundle\n"
        "  -> Post-release Telemetry -> Outcome -> Rollback Plan -> Intelligence feedback\n"
        "```\n"
    )
