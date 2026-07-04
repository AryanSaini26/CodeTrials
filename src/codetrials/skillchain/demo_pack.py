"""Skillchain demo pack generator (Phase 31).

Generates a polished, public-safe demo pack from real local pipeline output: numbered artifacts, the
report, a registry entry, an install plan and proof, an advisory, the Skillchain proof, a dashboard
walkthrough, demo scripts, and a README. Data is clearly labeled synthetic/local; no production/
customer/revenue claims.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from codetrials.skillchain.advisory import create_advisory
from codetrials.skillchain.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.skillchain.install_proof import build_install_proof, verify_install_proof
from codetrials.skillchain.pipeline import build_proof
from codetrials.skillchain.proof import verify_skillchain_proof
from codetrials.skillchain.registry import init_registry, publish_package
from codetrials.skillchain.report import build_report_html
from codetrials.skillchain.tools import analyze_tools


class DemoPackError(ValueError):
    pass


def generate_demo_pack(scenario: str, out_dir: Path, *, repo_root: Path | None = None) -> Path:
    if scenario not in DEMO_SCENARIOS:
        raise DemoPackError(f"unknown demo scenario: {scenario}")
    fixture = build_demo_fixture(scenario, repo_root=repo_root)
    package = fixture.package
    artifacts = fixture.artifacts
    proof = build_proof(package, artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    def _write_json(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    _write_json("01-package-manifest.json", artifacts.manifest)
    _write_json("02-package-inspection.json", package.public_metadata())
    _write_json("03-conformance.json", artifacts.conformance)
    _write_json("04-permissions.json", artifacts.permissions)
    _write_json("05-skill-bom.json", artifacts.sbom)
    _write_json("06-scan-result.json", artifacts.scan)
    _write_json("07-tool-analysis.json", analyze_tools(package).to_dict())
    _write_json("08-compatibility.json", artifacts.compatibility)
    _write_json("09-sandbox-validation.json", artifacts.sandbox_validation)
    _write_json("10-provenance.json", artifacts.provenance)
    _write_json("11-signature.json", artifacts.signature)

    entry: dict[str, object]
    with tempfile.TemporaryDirectory(prefix="ct-skillchain-registry-") as temp:
        registry = init_registry(Path(temp) / "registry")
        try:
            entry = publish_package(package, registry, confirm=True).to_dict()
        except Exception:
            entry = {"note": "registry publish skipped in demo"}
    _write_json("12-registry-entry.json", entry)
    _write_json("13-install-plan.json", artifacts.install_plan)

    install_proof = build_install_proof(
        package=package.public_metadata(), registry_entry=entry,
        signature=artifacts.signature, provenance=artifacts.provenance,
        sbom=artifacts.sbom, scan=artifacts.scan, compatibility=artifacts.compatibility,
        sandbox=artifacts.sandbox_validation, install_plan=artifacts.install_plan,
        decision=str(artifacts.install_plan.get("decision", "package_installed")))
    _write_json("14-install-proof.json", install_proof.to_dict())
    _write_json("15-advisory.json",
                create_advisory(package=str(artifacts.manifest.get("name")),
                                reason="stale", recommended_action="update").to_dict())
    _write_json("16-skillchain-proof.json", proof.to_dict())

    (out_dir / "17-skillchain-report.html").write_text(
        build_report_html(artifacts, proof), encoding="utf-8")
    (out_dir / "18-dashboard-walkthrough.md").write_text(_walkthrough(), encoding="utf-8")
    (out_dir / "demo-script-3min.md").write_text(_demo_3min(), encoding="utf-8")
    (out_dir / "demo-script-10min.md").write_text(_demo_10min(), encoding="utf-8")
    (out_dir / "architecture.md").write_text(_architecture(), encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nCapture the `/app/skillchain/*` dashboard pages here.\n",
        encoding="utf-8")

    verified = verify_skillchain_proof(proof) and verify_install_proof(install_proof)
    (out_dir / "README.md").write_text(_readme(proof.proof_id, verified), encoding="utf-8")
    return out_dir


def _readme(proof_id: str, verified: bool) -> str:
    return (
        "# CodeTrials Skillchain — demo pack\n\n"
        "All data here is **synthetic and local**. No production, customer, or revenue data is "
        "included; no third-party skill is auto-installed and no installed skill is auto-run.\n\n"
        "Generated from real local pipeline output over safe fixtures.\n\n"
        "## Verify\n\n```bash\n"
        "codetrials skillchain install-proof verify 14-install-proof.json\n```\n\n"
        f"Skillchain proof id `{proof_id}` verified at generation time: **{verified}**.\n"
    )


def _walkthrough() -> str:
    pages = ["packages", "registry", "conformance", "permissions", "sbom", "scans",
             "compatibility", "sandbox", "installs", "advisories", "revocations", "proofs",
             "metrics", "readiness"]
    lines = ["# Dashboard walkthrough", "", "Open the local dashboard and visit:", ""]
    lines += [f"- `/app/skillchain/{page}`" for page in pages]
    lines += ["", "All pages show statuses, buckets, and decisions only — no source or secrets."]
    return "\n".join(lines) + "\n"


def _demo_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "1. `codetrials skillchain package create --from-playbook <playbook.yaml>`\n"
        "2. `codetrials skillchain conformance check <pkg>` and `skillchain scan <pkg>`\n"
        "3. `codetrials skillchain sign <pkg>` then `skillchain verify <pkg>`\n"
        "4. `codetrials skillchain registry publish <pkg> --confirm`\n"
        "5. `codetrials skillchain install <name> --repo <fixture> --dry-run`\n\n"
        "Talking point: a verified playbook packaged, scanned, signed, and safely installable.\n"
    )


def _demo_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk the full flow: package -> conformance -> permissions -> Skill-BOM -> scan -> "
        "tools -> compatibility -> sandbox -> provenance/sign -> registry publish -> install "
        "plan -> install (dry-run then confirm) -> install proof -> advisory -> revoke.\n\n"
        "Emphasize: local-first, confirm-gated, no auto-install/auto-run, no global safety claims, "
        "and verifiable proofs.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "Skillchain is a trusted supply-chain layer above the WorkGraph Orchestrator and AgentOps. "
        "It packages verified playbooks and imported skills, runs conformance/scan/permission/"
        "tool/compatibility/sandbox checks, signs with provenance, publishes to a local private "
        "registry, and gates install/update/revoke behind policy and proofs. It reuses (never "
        "rebuilds) "
        "WorkGraph, AgentOps, rollout intelligence, runtime enforcement, proof signing, "
        "dashboards, APIs, SDKs, and the Intelligence Network.\n"
    )
