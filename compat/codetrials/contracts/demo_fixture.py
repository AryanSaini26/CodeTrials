"""Assurance Contract demo fixtures and demo pack (Trials 052).

Builds a polished, deterministic, source-free ``local_demo`` contract demo: a contract runs through
the full pipeline (create → compile → run → results → trend → exceptions → remediation → manifest →
proof → reports → renewal), and ``write_demo_pack`` writes the artifacts, demo scripts, and a
screenshot checklist. Everything is source-free and carries no fake claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.contracts import accountability, proof, renewal, reports, trend
from codetrials.contracts.common import sign_canonical
from codetrials.contracts.compiler import compile_contract
from codetrials.contracts.privacy import assert_contract_public_artifact, contained_output_path
from codetrials.contracts.profiles import build_contract, render_contract_yaml
from codetrials.contracts.run import run_contract

DEMO_SCENARIOS: tuple[str, ...] = (
    "continuous-assurance-default",
    "github-mcp-ci",
)


def _seed(root: Path, area: str, *, risk: str = "low", valid: bool = True) -> None:
    latest = root / ".codetrials" / area / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    body = {"proof_status": "valid" if valid else "invalid", "overall_risk_bucket": risk}
    signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
    (latest / f"{area}-proof.json").write_text(json.dumps(signed), encoding="utf-8")


def build_demo_fixture(scenario: str = "continuous-assurance-default") -> dict[str, object]:
    """Run the full contract pipeline deterministically and return the demo artifacts."""
    import tempfile

    scenario = scenario if scenario in DEMO_SCENARIOS else "continuous-assurance-default"
    profile = "github-mcp-ci" if scenario == "github-mcp-ci" else "continuous-assurance"
    with tempfile.TemporaryDirectory(prefix="codetrials-contract-demo-") as tmp:
        root = Path(tmp)
        # Nine met, one at-risk, one breached, one insufficient — a realistic mixed result.
        _seed(root, "identity", risk="low")
        _seed(root, "control-tower", risk="low")
        _seed(root, "change", risk="high")       # at risk
        _seed(root, "exposure", risk="critical")  # breached
        _seed(root, "mcp-trust", risk="low")
        _seed(root, "live", risk="low")
        _seed(root, "trust", risk="low")
        _seed(root, "gateway", risk="low")
        _seed(root, "adr", risk="low")
        _seed(root, "evidence-router", risk="low")
        contract = build_contract(profile)
        plan = compile_contract(contract)
        run = run_contract(root, contract)
    remediation = accountability.build_remediation_plan(run)
    remediation_summary = accountability.remediation_status(remediation)
    exception = accountability.build_exception(objective_category="mcp_trust")
    exceptions_state = accountability.expire_exceptions(
        {"exceptions": [exception]}, as_of_date="2026-08-01")
    ledger = {"entries": [
        {"contract_status": "at_risk", "insufficient_evidence_count": 1},
        {"contract_status": str(run["contract_status"]),
         "insufficient_evidence_count": int(str(run["insufficient_evidence_count"]))}]}
    trend_data = trend.build_trend(ledger)
    manifest = proof.build_manifest(
        run=run, exceptions_state=exceptions_state, remediation_state=remediation)
    signed = proof.build_proof(manifest)
    escalation = accountability.evaluate_escalation(run, remediation_summary)
    weekly = reports.build_weekly(run=run, trend=trend_data, exceptions=exceptions_state,
                                  remediation=remediation_summary, proof=signed)
    executive = reports.build_executive(run=run, trend=trend_data, escalation=escalation)
    qbr = reports.build_qbr(run=run, trend=trend_data)
    renewal_data = renewal.evaluate_renewal(
        run=run, trend=trend_data, remediation=remediation_summary, proof=signed, run_count=4,
        contract=contract)
    return {
        "scenario": scenario,
        "contract": contract,
        "compiled_plan": plan,
        "run": run,
        "trend": trend_data,
        "exceptions": exceptions_state,
        "remediation": remediation,
        "manifest": manifest,
        "proof": signed,
        "weekly": weekly,
        "executive": executive,
        "qbr": qbr,
        "renewal": renewal_data,
        "proof_valid": proof.verify_proof(signed),
    }


def _scripts(scenario: str) -> dict[str, str]:
    three = (
        f"# Assurance contract demo (3 min) — {scenario}\n\n"
        "1. `codetrials contract create --from-assessment latest --profile continuous-assurance`\n"
        "2. `codetrials contract validate latest && codetrials contract compile latest`\n"
        "3. `codetrials contract run latest`\n"
        "4. `codetrials contract results latest` — met, at-risk, breached, insufficient.\n"
        "5. `codetrials contract proof latest --out contract-proof.json`\n"
        "6. `codetrials-verify contract-proof.json` — independently verify.\n\n"
        "Everything is source-free and makes no external calls. local_demo.\n")
    ten = (
        f"# Assurance contract demo (10 min) — {scenario}\n\n"
        "Convert a completed assessment into a versioned assurance contract, run a weekly "
        "evaluation over existing evidence, detect a material degradation, track the remediation "
        "commitment, sign a proof, and produce the weekly/executive/QBR reports plus a renewal "
        "package. Source-free throughout; no external calls, no fabricated savings, ROI, or "
        "incident-prevention claims.\n")
    return {"3min": three, "10min": ten}


_SCREENSHOT_CHECKLIST = (
    "# Screenshot checklist\n\n"
    "- [ ] /contracts — contract overview + source-free banner\n"
    "- [ ] /contracts/[id]/objectives — objective scorecard\n"
    "- [ ] /contracts/[id]/trends — trend timeline\n"
    "- [ ] /contracts/[id]/exceptions — exception list\n"
    "- [ ] /contracts/[id]/remediation — remediation deadlines\n"
    "- [ ] /contracts/[id]/proof — proof verification card\n"
    "- [ ] /contracts/[id]/renewal — renewal-readiness panel\n"
)


def write_demo_pack(out: Path, *, scenario: str = "continuous-assurance-default") -> Path:
    """Write a source-free assurance contract demo pack to ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    fixture = build_demo_fixture(scenario)
    json_artifacts: dict[str, object] = {
        "compiled-plan.json": fixture["compiled_plan"],
        "assurance-run.json": fixture["run"],
        "trend.json": fixture["trend"],
        "exceptions.json": fixture["exceptions"],
        "remediation.json": fixture["remediation"],
        "evidence-manifest.json": fixture["manifest"],
        "contract-proof.json": fixture["proof"],
        "renewal-readiness.json": fixture["renewal"],
    }
    text_artifacts: dict[str, str] = {
        "README.md": _readme(scenario),
        "contract.yaml": render_contract_yaml(fixture["contract"]),
        "weekly-assurance.html": reports.render_html(fixture["weekly"], title="Weekly assurance"),
        "executive-assurance.html": reports.render_html(
            fixture["executive"], title="Executive assurance"),
        "quarterly-review.html": reports.render_html(fixture["qbr"], title="Quarterly review"),
        "screenshot-checklist.md": _SCREENSHOT_CHECKLIST,
    }
    scripts = _scripts(scenario)
    text_artifacts["demo-script-3min.md"] = scripts["3min"]
    text_artifacts["demo-script-10min.md"] = scripts["10min"]

    for name, payload in json_artifacts.items():
        assert_contract_public_artifact(payload, source=name)
        contained_output_path(out, out / name).write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for name, text in text_artifacts.items():
        assert_contract_public_artifact(text, source=name)
        contained_output_path(out, out / name).write_text(text, encoding="utf-8")
    renewal.write_package(out / "renewal-package", fixture["renewal"])
    return out


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials Continuous Assurance — demo pack (local_demo)\n\n"
        f"Scenario: `{scenario}`.\n\n"
        "A source-free walkthrough of an AI Agent Assurance Contract: create, compile, run, review "
        "results, track exceptions and remediation, sign a proof, and produce weekly/executive/QBR "
        "reports plus a renewal package. Categories, buckets, and hashes only — no source, "
        "prompts, logs, diffs, names, URLs, or identities.\n\n"
        "No fabricated savings, ROI, incident-prevention, customer, or compliance claims.\n")
