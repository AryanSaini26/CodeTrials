"""Incident demo pack generation."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from codetrials.incident import (
    build_attribution,
    build_causal_graph,
    build_incident_impact,
    build_incident_proof,
    build_policy_update_plan,
    build_recovery_plan,
    build_timeline,
    classify_incident_failure,
    generate_followups,
    generate_postmortem,
    link_release_records,
    save_attribution,
    save_causal_graph,
    save_failure_classification,
    save_followups,
    save_impact,
    save_incident_proof,
    save_incident_signal,
    save_incident_timeline,
    save_policy_update_plan,
    save_postmortem,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_incident_evidence_bundle,
    verify_incident_proof,
    verify_recovery,
)
from codetrials.incident.demo_fixture import build_demo_fixture
from codetrials.incident.evidence_bundle import build_incident_evidence_bundle
from codetrials.incident.store import incident_latest_dir

_SCENARIO_ALIASES: dict[str, str] = {
    "ai-payment-regression-incident": "ai-payment-regression",
    "ai-auth-regression-incident": "ai-auth-regression",
}

_COPIES: tuple[tuple[str, str], ...] = (
    ("incident.json", "01-incident.json"),
    ("linked-release.json", "02-linked-release.json"),
    ("timeline.json", "03-timeline.json"),
    ("causal-graph.json", "04-causal-graph.json"),
    ("attribution.json", "05-attribution.json"),
    ("failure-classification.json", "06-failure-classification.json"),
    ("impact.json", "07-impact.json"),
    ("recovery-plan.json", "08-recovery-plan.json"),
    ("recovery-verification.json", "09-recovery-verification.json"),
    ("postmortem.md", "10-postmortem.md"),
    ("followups.json", "11-followups.json"),
    ("policy-update-plan.json", "12-policy-update-plan.json"),
    ("incident-proof.json", "13-incident-proof.json"),
)


def generate_incident_demo_pack(scenario: str, out_dir: Path) -> Path:
    normalized = _SCENARIO_ALIASES.get(scenario, scenario)
    fixture = build_demo_fixture(normalized)
    if fixture.release is None:
        raise ValueError(f"scenario does not include release evidence: {scenario}")

    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="codetrials-incident-demo-") as directory:
        repo_root = Path(directory)
        signal = fixture.incident
        linkage = link_release_records(signal, (fixture.release,))
        timeline = build_timeline(signal, linked_release=linkage)
        graph = build_causal_graph(signal, linkage=linkage, timeline=timeline)
        attribution = build_attribution(signal, linkage)
        classification = classify_incident_failure(
            signal,
            linkage=linkage,
            attribution=attribution,
        )
        impact = build_incident_impact(signal, classification=classification)
        recovery_plan = build_recovery_plan(
            signal,
            linkage=linkage,
            classification=classification,
            impact=impact,
            attribution=attribution,
        )
        recovery_verification = verify_recovery(
            signal,
            plan=recovery_plan,
            linkage=linkage,
            classification=classification,
            impact=impact,
        )
        postmortem = generate_postmortem(
            signal,
            timeline=timeline,
            attribution=attribution,
            classification=classification,
            impact=impact,
            recovery_plan=recovery_plan,
            recovery_verification=recovery_verification,
        )
        followups = generate_followups(
            signal,
            classification=classification,
            recovery_plan=recovery_plan,
            recovery_verification=recovery_verification,
            attribution=attribution,
        )
        policy_update = build_policy_update_plan(
            signal,
            classification=classification,
            followups=followups,
            recovery_verification=recovery_verification,
        )

        save_incident_signal(repo_root, signal)
        save_release_linkage(repo_root, linkage)
        save_incident_timeline(repo_root, timeline)
        save_causal_graph(repo_root, graph)
        save_attribution(repo_root, attribution)
        save_failure_classification(repo_root, classification)
        save_impact(repo_root, impact)
        save_recovery_plan(repo_root, recovery_plan)
        save_recovery_verification(repo_root, recovery_verification)
        save_postmortem(repo_root, signal.incident_id, postmortem)
        save_followups(repo_root, followups)
        save_policy_update_plan(repo_root, policy_update)
        proof = build_incident_proof(repo_root)
        save_incident_proof(repo_root, proof)
        proof_verification = verify_incident_proof(proof, repo_root=repo_root)

        latest = incident_latest_dir(repo_root)
        for source, target in _COPIES:
            shutil.copyfile(latest / source, out_dir / target)
        bundle = build_incident_evidence_bundle(
            repo_root,
            "latest",
            out_dir / "14-incident-evidence-bundle.zip",
        )
        bundle_verification = verify_incident_evidence_bundle(bundle)

    (out_dir / "proof-verification.json").write_text(
        json.dumps(
            {
                "proof": proof_verification.to_dict(),
                "bundle": bundle_verification.to_dict(),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "README.md").write_text(_readme(scenario, fixture.scenario), encoding="utf-8")
    (out_dir / "15-dashboard-walkthrough.md").write_text(
        _dashboard_walkthrough(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_script_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_script_10min(), encoding="utf-8")
    (out_dir / "architecture.md").write_text(_architecture(), encoding="utf-8")
    screenshots = out_dir / "screenshots"
    screenshots.mkdir(exist_ok=True)
    (screenshots / "README.md").write_text(_screenshots_readme(), encoding="utf-8")
    return out_dir


def _readme(requested: str, scenario: str) -> str:
    return (
        f"# CodeTrials incident demo pack — {requested}\n\n"
        f"Scenario: `{scenario}`. This pack is generated from real local CodeTrials incident "
        "builders using deterministic public-safe demo data.\n\n"
        "## Verification\n\n"
        "- Inspect `13-incident-proof.json` for the signed public proof.\n"
        "- Inspect `proof-verification.json` for proof and evidence-bundle verification output.\n"
        "- Verify `14-incident-evidence-bundle.zip` with "
        "`codetrials incident evidence verify 14-incident-evidence-bundle.zip`.\n\n"
        "No production, customer, revenue, private source, secret, or raw provider payload "
        "claims are made by this demo pack.\n"
    )


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. Open the local CodeTrials dashboard.\n"
        "2. Navigate to Incidents.\n"
        "3. Review summary, timeline, causal graph, attribution, recovery, postmortem, "
        "follow-ups, proof, metrics, and readiness.\n"
        "4. Cross-check proof verification before discussing conclusions.\n"
    )


def _script_3min() -> str:
    return (
        "# 3-minute demo script\n\n"
        "1. Show the public-safe incident signal.\n"
        "2. Show release linkage and timeline.\n"
        "3. Show attribution and recovery plan.\n"
        "4. Show proof verification and explain that the demo uses local fixture data only.\n"
    )


def _script_10min() -> str:
    return (
        "# 10-minute demo script\n\n"
        "1. Start with the problem: AI-generated changes can contribute to incidents.\n"
        "2. Walk through incident ingestion, release linkage, and causal evidence.\n"
        "3. Review attribution confidence and limitations.\n"
        "4. Review recovery plan, verification, postmortem, follow-ups, and policy update.\n"
        "5. Verify the proof and evidence bundle.\n"
        "6. Close with trust boundaries: local demo data, no production/customer claims.\n"
    )


def _architecture() -> str:
    return (
        "# Incident demo architecture\n\n"
        "The pack is generated by running CodeTrials incident builders locally over "
        "deterministic demo data. The data flow is incident signal → release linkage → "
        "timeline → causal graph → attribution → failure/impact → recovery → postmortem → "
        "follow-ups → policy update → proof → evidence bundle.\n\n"
        "Artifacts contain categories, buckets, decisions, reason codes, hashes, and "
        "signatures. Private operational data is intentionally absent.\n"
    )


def _screenshots_readme() -> str:
    return (
        "# Screenshots\n\n"
        "Add screenshots captured from the local dashboard here. Do not add production "
        "data, customer identifiers, source code, logs, secrets, or external provider payloads.\n"
    )
