"""Audit package export (Phase 20).

Generates an auditor/internal-review package from the trust artifacts, with a README that explains
scope and limitations and a proof-verification note. Public-safe: no raw private data. This is an
evidence package, not an audit or certification.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

AUDIT_FILES: tuple[str, ...] = (
    "README.md",
    "evidence-index.json",
    "governance-inventory.json",
    "control-evaluation.json",
    "framework-map.json",
    "trust-score.json",
    "gap-analysis.json",
    "questionnaire-answers.md",
    "trust-proof.json",
    "proof-verification.md",
    "limitations.md",
)


def _dump(obj: object) -> str:
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def generate_audit_package(artifacts: dict[str, object], out_dir: Path) -> Path:
    """Generate an audit package under ``out_dir`` from the trust artifacts."""
    out_dir.mkdir(parents=True, exist_ok=True)

    proof_valid = "not verified"
    proof = artifacts.get("trust-proof.json")
    if isinstance(proof, dict):
        from codetrials.trust.proof import proof_from_dict, verify_proof

        proof_valid = "valid" if verify_proof(
            proof_from_dict(cast("dict[str, object]", proof))) else "INVALID"

    writes: dict[str, str] = {
        "evidence-index.json": _dump(artifacts.get("evidence-index.json", {})),
        "governance-inventory.json": _dump(artifacts.get("governance-inventory.json", {})),
        "control-evaluation.json": _dump(artifacts.get("control-evaluation.json", {})),
        "framework-map.json": _dump(artifacts.get("framework-map.json", {})),
        "trust-score.json": _dump(artifacts.get("trust-score.json", {})),
        "gap-analysis.json": _dump(artifacts.get("gap-analysis.json", {})),
        "questionnaire-answers.md": _questionnaire_md(artifacts),
        "trust-proof.json": _dump(artifacts.get("trust-proof.json", {})),
        "proof-verification.md": (
            "# Proof verification\n\n"
            f"Trust proof signature: **{proof_valid}**.\n\n"
            "Verify locally with `codetrials trust proof verify trust-proof.json`.\n"),
        "limitations.md": _limitations(),
        "README.md": _readme(),
    }
    for name, text in writes.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    return out_dir


def _questionnaire_md(artifacts: dict[str, object]) -> str:
    value = artifacts.get("questionnaire-answers.md")
    if isinstance(value, str):
        return value
    return "# Questionnaire answers\n\nNot generated for this package.\n"


def _readme() -> str:
    return (
        "# AI Agent governance audit package\n\n"
        "This package contains **evidence-backed** governance artifacts for internal review or "
        "auditor consumption. It is a package of local evidence, **not** an audit, certification, "
        "or compliance attestation.\n\n"
        "Contents: evidence index, governance inventory, control evaluation, framework mapping, "
        "trust score, gap analysis, questionnaire answers, a signed trust proof, and a proof "
        "verification note.\n\n"
        "All artifacts are public-safe: categories, buckets, hashes, reason codes, and signatures "
        "only.\n")


def _limitations() -> str:
    return (
        "# Limitations\n\n"
        "- This package reflects local, evidence-backed governance signals only.\n"
        "- It is not an audit, certification, or compliance attestation (ISO, SOC 2, EU AI Act, "
        "etc.).\n"
        "- Framework mappings are readiness signals, not conformance claims.\n"
        "- Demo data (if present) is clearly labeled and must not be treated as production "
        "evidence.\n")


def audit_package_files() -> tuple[str, ...]:
    return AUDIT_FILES
