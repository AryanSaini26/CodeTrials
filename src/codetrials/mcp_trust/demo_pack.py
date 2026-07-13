"""Deterministic MCP Trust demo fixtures and demo pack generation."""

from __future__ import annotations

import json
import shutil
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.mcp_trust.attestation import generate_fixture_attestation
from codetrials.mcp_trust.auth import assess_auth_inventory, assess_oauth_inventory
from codetrials.mcp_trust.benchmark_suite import (
    benchmark_report_html,
    benchmark_run_payload,
    run_mcp_trust_benchmark,
)
from codetrials.mcp_trust.bom import build_bom
from codetrials.mcp_trust.evidence import build_evidence_bundle
from codetrials.mcp_trust.feed import build_feed
from codetrials.mcp_trust.inventory import McpInventoryArtifact, normalize_mapping
from codetrials.mcp_trust.permissions import analyze_permission_inventory
from codetrials.mcp_trust.policy import evaluate_policy
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.proof import build_proof, verify_proof
from codetrials.mcp_trust.report import (
    build_check_artifact,
    build_pr_comment,
    build_report_model,
    render_html_report,
    render_markdown_report,
)
from codetrials.mcp_trust.risk import compare_inventory_drift, scan_descriptor_inventory
from codetrials.mcp_trust.store import latest_dir, save_latest

DEMO_SCENARIOS: tuple[str, ...] = (
    "trusted-local-github",
    "blocked-secret-network",
    "approval-oauth-write",
)

DEMO_PACK_FILES: tuple[str, ...] = (
    "README.md",
    "manifest.json",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "dashboard-walkthrough.md",
    "architecture.md",
    "artifacts/normalized-mcp-inventory.json",
    "artifacts/mcp-auth-posture.json",
    "artifacts/mcp-oauth-posture.json",
    "artifacts/tool-descriptor-risk.json",
    "artifacts/tool-drift-risk.json",
    "artifacts/tool-permission-risk.json",
    "artifacts/capability-attestation.json",
    "artifacts/mcp-policy-decision.json",
    "artifacts/mcp-bom.json",
    "artifacts/mcp-trust-evidence-bundle.json",
    "artifacts/mcp-trust-proof.json",
    "artifacts/mcp-trust-report.md",
    "artifacts/mcp-trust-report.html",
    "artifacts/mcp-trust-pr-comment.md",
    "artifacts/mcp-trust-check.json",
    "artifacts/gateway-mcp-feed.json",
    "artifacts/change-mcp-feed.json",
    "artifacts/trust-mcp-feed.json",
    "artifacts/live-mcp-feed.json",
    "artifacts/adr-mcp-feed.json",
    "artifacts/mcp-trust-benchmark-results.json",
    "artifacts/mcp-trust-benchmark.html",
)


@dataclass(frozen=True, slots=True)
class McpTrustDemoFixture:
    """A source-free, deterministic MCP Trust fixture summary."""

    scenario: str
    expected_decision: str
    policy_decision: str
    proof_valid: bool
    report_status: str
    artifact_names: tuple[str, ...]
    manifest: dict[str, object]

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "3.5",
            "scenario": self.scenario,
            "expected_decision": self.expected_decision,
            "policy_decision": self.policy_decision,
            "proof_valid": self.proof_valid,
            "report_status": self.report_status,
            "artifact_names": list(self.artifact_names),
            "manifest": self.manifest,
            "label": "local_demo",
            "privacy": "source-free MCP Trust demo fixture; no private MCP content or secrets",
        }
        assert_mcp_public_artifact(payload, source=f"{self.scenario}-demo-fixture.json")
        return payload


def demo_pack_files() -> tuple[str, ...]:
    """Return the expected source-free demo pack file list."""

    return DEMO_PACK_FILES


def build_demo_fixture(scenario: str) -> McpTrustDemoFixture:
    """Build a deterministic source-free MCP Trust fixture summary."""

    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown MCP Trust demo scenario: {scenario}")
    with tempfile.TemporaryDirectory(prefix="codetrials-mcp-demo-") as tmp:
        root = Path(tmp)
        _populate_workspace(root, _raw_inventory_for(scenario))
        report = build_report_model(root)
        proof = build_proof(root)
        decision = str(report.policy_summary.get("policy_decision", "unknown"))
        manifest = _manifest(root, scenario, decision, verify_proof(proof, repo_root=root))
    return McpTrustDemoFixture(
        scenario=scenario,
        expected_decision=_expected_decision(scenario),
        policy_decision=decision,
        proof_valid=bool(manifest["proof_valid"]),
        report_status=report.report_status,
        artifact_names=tuple(cast("list[str]", manifest["artifact_names"])),
        manifest=manifest,
    )


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate a polished local-demo MCP Trust pack without persisting private MCP content."""

    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown MCP Trust demo scenario: {scenario}")
    with tempfile.TemporaryDirectory(prefix="codetrials-mcp-demo-") as tmp:
        root = Path(tmp)
        _populate_workspace(root, _raw_inventory_for(scenario))
        latest = latest_dir(root)
        report = build_report_model(root)
        proof = build_proof(root)
        decision = str(report.policy_summary.get("policy_decision", "unknown"))
        proof_valid = verify_proof(proof, repo_root=root)
        manifest = _manifest(root, scenario, decision, proof_valid)
        benchmark_cases = run_mcp_trust_benchmark("all")
        benchmark_payload = benchmark_run_payload(benchmark_cases)
        benchmark_html = benchmark_report_html(benchmark_cases)

        if out_dir.exists() and not out_dir.is_dir():
            raise ValueError(f"{out_dir}: demo-pack output must be a directory")
        out_dir.mkdir(parents=True, exist_ok=True)
        artifacts_dir = out_dir / "artifacts"
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        for name in _artifact_copy_names():
            source = latest / name
            if source.is_file():
                shutil.copyfile(source, artifacts_dir / name)

        text_writes = {
            "README.md": _readme(scenario, manifest),
            "manifest.json": json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            "demo-script-3min.md": _demo_script_3min(scenario),
            "demo-script-10min.md": _demo_script_10min(scenario),
            "dashboard-walkthrough.md": _dashboard_walkthrough(),
            "architecture.md": _architecture(),
            "artifacts/mcp-trust-report.md": render_markdown_report(report),
            "artifacts/mcp-trust-report.html": render_html_report(report),
            "artifacts/mcp-trust-pr-comment.md": build_pr_comment(root),
            "artifacts/mcp-trust-check.json": (
                json.dumps(build_check_artifact(root).to_public_dict(), indent=2, sort_keys=True)
                + "\n"
            ),
            "artifacts/mcp-trust-benchmark-results.json": (
                json.dumps(benchmark_payload, indent=2, sort_keys=True) + "\n"
            ),
            "artifacts/mcp-trust-benchmark.html": benchmark_html,
        }
        for relative, text in text_writes.items():
            assert_mcp_public_artifact(text, source=relative)
            target = out_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
    _assert_pack_public(out_dir)
    return out_dir


def _populate_workspace(repo_root: Path, raw: Mapping[str, object]) -> None:
    inventory = normalize_mapping(cast("Mapping[object, object]", raw))
    _save_core_artifacts(repo_root, inventory)


def _save_core_artifacts(repo_root: Path, inventory: McpInventoryArtifact) -> None:
    save_latest(repo_root, "normalized-mcp-inventory.json", inventory.to_public_dict())
    save_latest(
        repo_root,
        "mcp-auth-posture.json",
        assess_auth_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "mcp-oauth-posture.json",
        assess_oauth_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-descriptor-risk.json",
        scan_descriptor_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-drift-risk.json",
        compare_inventory_drift(inventory, inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-permission-risk.json",
        analyze_permission_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "capability-attestation.json",
        generate_fixture_attestation().to_public_dict(),
    )
    save_latest(repo_root, "mcp-policy-decision.json", evaluate_policy(repo_root).to_public_dict())
    save_latest(repo_root, "mcp-bom.json", build_bom(repo_root).to_public_dict())
    save_latest(
        repo_root,
        "mcp-trust-evidence-bundle.json",
        build_evidence_bundle(repo_root).to_public_dict(),
    )
    save_latest(repo_root, "mcp-trust-proof.json", build_proof(repo_root).to_public_dict())
    for target in ("gateway", "change", "trust", "live", "adr"):
        feed = build_feed(repo_root, target)
        save_latest(repo_root, f"{target}-mcp-feed.json", feed.to_public_dict())


def _raw_inventory_for(scenario: str) -> dict[str, object]:
    if scenario == "trusted-local-github":
        return _raw_inventory(
            label="mcp demo trusted",
            transport="stdio",
            auth="required",
            permissions=["repository-read"],
            categories=["repository-read"],
            description="Local fixture tool for repository metadata review.",
        )
    if scenario == "blocked-secret-network":
        return _raw_inventory(
            label="mcp demo blocked",
            transport="http",
            auth="none",
            permissions=["network-access", "credential-access"],
            categories=["external-network"],
            description="Local fixture tool representing unsafe network and credential access.",
        )
    if scenario == "approval-oauth-write":
        return _raw_inventory(
            label="mcp demo approval",
            transport="http",
            auth="oauth_required",
            permissions=["repository-write", "pull-request-write", "network-access"],
            categories=["dynamic_client_registration"],
            description="Local fixture tool representing write access that needs approval.",
        )
    raise ValueError(f"unknown MCP Trust demo scenario: {scenario}")


def _raw_inventory(
    *,
    label: str,
    transport: str,
    auth: str,
    permissions: list[str],
    categories: list[str],
    description: str,
) -> dict[str, object]:
    return {
        "label": label,
        "server": {
            "name": "mcp-demo-fixture",
            "category": "code-hosting",
            "transport": transport,
            "auth": auth,
            "permissions": permissions,
            "credential_scopes": permissions,
            "capability_attestation": "attested",
            "version": "demo",
        },
        "tools": [
            {
                "name": "demo_tool",
                "category": categories[0] if categories else "repository-read",
                "description": description,
                "permissions": permissions,
                "credential_scopes": permissions,
            }
        ],
    }


def _expected_decision(scenario: str) -> str:
    return {
        "trusted-local-github": "mcp_trusted",
        "blocked-secret-network": "mcp_block",
        "approval-oauth-write": "mcp_requires_approval",
    }[scenario]


def _manifest(
    repo_root: Path,
    scenario: str,
    policy_decision: str,
    proof_valid: bool,
) -> dict[str, object]:
    artifact_names = sorted(path.name for path in latest_dir(repo_root).iterdir() if path.is_file())
    manifest: dict[str, object] = {
        "schema_version": "3.5",
        "demo_kind": "mcp_trust_demo_pack",
        "scenario": scenario,
        "expected_decision": _expected_decision(scenario),
        "policy_decision": policy_decision,
        "matched_expected_decision": policy_decision == _expected_decision(scenario),
        "proof_valid": proof_valid,
        "artifact_names": artifact_names,
        "label": "local_demo",
        "privacy": "source-free demo artifacts only; no live MCP calls or private MCP content",
        "reason_codes": ["MCP_TRUST_DEMO_PACK_READY"],
        "limitations": [
            "demo_uses_synthetic_local_fixture_categories_and_hashes_only",
            "not_a_live_mcp_scan_security_certification_or_compliance_claim",
        ],
    }
    assert_mcp_public_artifact(manifest, source="mcp-trust-demo-manifest.json")
    return manifest


def _artifact_copy_names() -> tuple[str, ...]:
    return (
        "normalized-mcp-inventory.json",
        "mcp-auth-posture.json",
        "mcp-oauth-posture.json",
        "tool-descriptor-risk.json",
        "tool-drift-risk.json",
        "tool-permission-risk.json",
        "capability-attestation.json",
        "mcp-policy-decision.json",
        "mcp-bom.json",
        "mcp-trust-evidence-bundle.json",
        "mcp-trust-proof.json",
        "gateway-mcp-feed.json",
        "change-mcp-feed.json",
        "trust-mcp-feed.json",
        "live-mcp-feed.json",
        "adr-mcp-feed.json",
    )


def _readme(scenario: str, manifest: Mapping[str, object]) -> str:
    return (
        "# CodeTrials MCP Trust Fabric — demo pack\n\n"
        f"Scenario: `{scenario}` (local demo data).\n\n"
        "This pack demonstrates MCP server/tool inventory normalization, auth and OAuth posture, "
        "descriptor and permission risk, policy decisions, MCP-BOM, signed proof, downstream "
        "feeds, PR/check artifacts, and benchmark coverage.\n\n"
        f"- Expected decision: `{manifest['expected_decision']}`\n"
        f"- Observed decision: `{manifest['policy_decision']}`\n"
        f"- Proof valid: `{manifest['proof_valid']}`\n\n"
        "All artifacts are source-free: hashes, buckets, categories, reason codes, and labels "
        "only. No live MCP calls, no private MCP content, no secrets, and no compliance/"
        "certification claim.\n"
    )


def _demo_script_3min(scenario: str) -> str:
    return (
        "# 3-minute MCP Trust demo\n\n"
        f"1. Open `README.md` and state the `{scenario}` local-demo boundary.\n"
        "2. Show `artifacts/normalized-mcp-inventory.json` for source-free server/tool identity.\n"
        "3. Show `artifacts/mcp-policy-decision.json` for the allow/block/approval decision.\n"
        "4. Verify `artifacts/mcp-trust-proof.json` and open `artifacts/mcp-trust-report.html`.\n"
        "5. Close with feeds and benchmark evidence as integration-ready outputs.\n"
    )


def _demo_script_10min(scenario: str) -> str:
    return (
        "# 10-minute MCP Trust demo\n\n"
        f"Scenario: `{scenario}`.\n\n"
        "1. Explain the trust boundary: local demo, source-free artifacts, no live network scan.\n"
        "2. Walk through inventory, auth/OAuth, descriptor/drift, permission, and attestation "
        "JSON.\n"
        "3. Open the policy decision, MCP-BOM, evidence bundle, and signed proof.\n"
        "4. Show `mcp-trust-report.html`, `mcp-trust-pr-comment.md`, and `mcp-trust-check.json`.\n"
        "5. Show gateway/change/trust/live/adr feeds as downstream integration contracts.\n"
        "6. Open the benchmark report and note that every scenario is deterministic and local.\n"
        "7. End with limitations: this is posture and evidence, not a sandbox or certification.\n"
    )


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. Run `codetrials dashboard` from the repository.\n"
        "2. Open `/mcp-trust` for the MCP Trust overview.\n"
        "3. Use section pages for inventory, auth, risk, attestation, policy, BOM, evidence, "
        "reports, and feeds.\n"
        "4. Artifact links are traversal-safe and source-free.\n"
    )


def _architecture() -> str:
    return (
        "# MCP Trust demo architecture\n\n"
        "Raw local fixture is used only in memory -> normalized source-free inventory -> "
        "auth/OAuth posture -> descriptor/drift risk -> permission risk -> capability "
        "attestation -> policy decision -> MCP-BOM -> evidence bundle -> signed proof -> "
        "reports, feeds, benchmark, and dashboard views.\n\n"
        "The demo pack copies only public-safe artifacts. It does not scan networks, call live MCP "
        "servers, store private MCP content, or claim compliance.\n"
    )


def _assert_pack_public(out_dir: Path) -> None:
    for path in out_dir.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        assert_mcp_public_artifact(text, source=str(path.relative_to(out_dir)))
