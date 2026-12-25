"""Trust Center demo pack (Phase 33).

Generates a polished, deterministic Trust Center demo pack from a demo fixture. All data is clearly
labeled local/demo; no fake production/customer/revenue claims; no forbidden data in public
artifacts; no compliance/certification claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.trust.audit_package import generate_audit_package
from codetrials.trust.demo_fixture import build_demo_fixture
from codetrials.trust.report import render_html as render_report_html

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "01-evidence-index.json",
    "02-evidence-freshness.json",
    "03-governance-inventory.json",
    "04-control-library.json",
    "05-control-evaluation.json",
    "06-framework-map.json",
    "07-trust-score.json",
    "08-gap-analysis.json",
    "09-governance-roadmap.json",
    "10-questionnaire.json",
    "11-questionnaire-answers.md",
    "12-trust-center.html",
    "14-trust-proof.json",
    "15-agent-trust-report.html",
    "16-dashboard-walkthrough.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "architecture.md",
)


def demo_pack_files() -> tuple[str, ...]:
    return DEMO_FILES


def _dump(obj: object) -> str:
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate a full Trust Center demo pack for ``scenario`` under ``out_dir``."""
    from codetrials.trust.controls import export_library

    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(parents=True, exist_ok=True)

    writes: dict[str, str] = {
        "01-evidence-index.json": _dump(fixture["evidence_index"]),
        "02-evidence-freshness.json": _dump(fixture["freshness"]),
        "03-governance-inventory.json": _dump(fixture["inventory"]),
        "04-control-library.json": _dump(export_library()),
        "05-control-evaluation.json": _dump(fixture["evaluation"]),
        "06-framework-map.json": _dump(fixture["framework_map"]),
        "07-trust-score.json": _dump(fixture["score"]),
        "08-gap-analysis.json": _dump(fixture["gaps"]),
        "09-governance-roadmap.json": _dump(fixture["roadmap"]),
        "10-questionnaire.json": _dump(fixture["questionnaire"]),
        "11-questionnaire-answers.md": str(fixture["answers_md"]),
        "12-trust-center.html": str(fixture["center_html"]),
        "14-trust-proof.json": _dump(fixture["proof"]),
        "15-agent-trust-report.html": render_report_html(
            fixture["report"]),  # type: ignore[arg-type]
        "16-dashboard-walkthrough.md": _dashboard_walkthrough(),
        "demo-script-3min.md": _demo_script_3min(scenario),
        "demo-script-10min.md": _demo_script_10min(scenario),
        "architecture.md": _architecture(),
        "README.md": _readme(scenario, fixture),
    }
    for name, text in writes.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nAdd dashboard screenshots here. All demo data is local/fixture.\n",
        encoding="utf-8")

    audit_dir = out_dir / "13-audit-package"
    generate_audit_package({
        "evidence-index.json": fixture["evidence_index"],
        "governance-inventory.json": fixture["inventory"],
        "control-evaluation.json": fixture["evaluation"],
        "framework-map.json": fixture["framework_map"],
        "trust-score.json": fixture["score"],
        "gap-analysis.json": fixture["gaps"],
        "questionnaire-answers.md": fixture["answers_md"],
        "trust-proof.json": fixture["proof"],
    }, audit_dir)
    return out_dir


def _readme(scenario: str, fixture: dict[str, object]) -> str:
    return (
        "# CodeTrials Agent Trust Center — demo pack\n\n"
        f"Scenario: **{scenario}** (local demo data).\n\n"
        "This pack shows CodeTrials indexing existing evidence, mapping controls to AI-governance "
        "frameworks, scoring trust posture, finding gaps, answering security questionnaires, and "
        "producing a signed, verifiable trust proof.\n\n"
        f"- Trust posture: `{fixture['expected_score_bucket']}`\n"
        f"- Proof verification: {'valid' if fixture['proof_valid'] else 'not verified'}\n\n"
        "All artifacts are public-safe: categories, buckets, hashes, reason codes, and signatures "
        "only. Fixture data only; not production or customer data. **Not a certification, audit, "
        "or compliance claim.**\n")


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. `/app/trust` — overview.\n"
        "2. `/app/trust/evidence` — indexed evidence.\n"
        "3. `/app/trust/controls` — control evaluation.\n"
        "4. `/app/trust/frameworks` — framework readiness.\n"
        "5. `/app/trust/score` — trust posture.\n"
        "6. `/app/trust/gaps` — governance gaps.\n"
        "7. `/app/trust/proofs` — signed proof.\n")


def _demo_script_3min(scenario: str) -> str:
    return (
        "# 3-minute Trust Center demo\n\n"
        f"1. Index evidence and build the governance inventory ({scenario}).\n"
        "2. Evaluate controls and map to ISO 42001 readiness.\n"
        "3. Score trust posture and show governance gaps.\n"
        "4. Verify the signed trust proof.\n")


def _demo_script_10min(scenario: str) -> str:
    return (
        "# 10-minute Trust Center demo\n\n"
        f"Scenario: {scenario}.\n\n"
        "1. Index evidence from Gateway, Enterprise, Red Team, ADR, Skillchain, WorkGraph, and "
        "AgentOps proofs.\n"
        "2. Measure evidence freshness; build the governance inventory and coverage.\n"
        "3. Evaluate controls; map to ISO 42001 / NIST AI RMF / EU AI Act readiness.\n"
        "4. Score trust posture in buckets; analyze gaps and generate a remediation roadmap.\n"
        "5. Generate and answer a customer security questionnaire (evidence-backed).\n"
        "6. Generate a redacted customer-facing Trust Center and a signed trust proof.\n"
        "7. Verify the proof offline and open the buyer-ready governance report.\n")


def _architecture() -> str:
    return (
        "# Trust Center demo architecture\n\n"
        "Evidence index -> freshness -> governance inventory -> control library -> control "
        "evaluation -> framework mapping -> trust score -> gaps -> roadmap -> questionnaire "
        "answers -> trust center -> audit package -> signed trust proof.\n\n"
        "The Trust Center reuses existing CodeTrials proofs and evidence; it indexes and packages "
        "them and never rebuilds the underlying systems. Framework mappings are readiness signals, "
        "not certifications.\n")
