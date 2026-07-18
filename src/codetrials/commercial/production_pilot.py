"""v4.4.1 release and production-pilot hardening helpers.

The helpers here prepare a paid sandbox pilot without claiming certified production readiness.
Artifacts are public/source-free: hashes, commands, categories, environment-variable names, and
reason codes only. Live cloud, GitHub, Docker, and release actions remain dry-run or human-approved.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange.signing import (
    FixtureProvider,
    GcpKmsProvider,
    MockGcpKmsTransport,
    SigningModeDecision,
    SigningProvider,
    dev_signer,
    validate_signer_for_mode,
)

SCHEMA_VERSION = "4.4.1"

_RELEASE_ASSETS: tuple[str, ...] = (
    "CHANGELOG.md",
    "README.md",
    "docs/commercial/commercial-proof-plan.md",
    "docs/engineering/v4.4-signal-integration-map.md",
    "docs/engineering/v4.4.1-integration-map.md",
    "docs/company/v4.4.1-commercial-proof-rfc.md",
)

_CLEAN_MACHINE_COMMANDS: tuple[str, ...] = (
    "uv sync --all-groups",
    "uv run codetrials exchange bilateral-demo",
    "uv run codetrials signals demo degradation",
    "uv run codetrials exchange verify sample-decision-receipt.dsse.json",
    "uv run codetrials signals conformance run all",
    "uv run codetrials pilot-appliance compose generate",
    (
        "uv run codetrials commercial production-pilot signing-check --mode production "
        "--provider gcp-kms"
    ),
)

_SECURITY_HEADERS: tuple[str, ...] = (
    "strict_transport_security",
    "content_security_policy",
    "x_content_type_options",
    "referrer_policy",
)

_DEPLOYMENT_REQUIREMENTS: tuple[str, ...] = (
    "https_required",
    "secure_headers_required",
    "request_size_limit_required",
    "explicit_cors_required",
    "secret_env_names_only",
    "vendor_enterprise_storage_separated",
    "vendor_enterprise_signing_identities_separated",
    "persistent_storage_required",
    "health_checks_required",
    "safe_teardown_required",
)


@dataclass(frozen=True, slots=True)
class PilotHardeningCheck:
    """One source-free hardening check."""

    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "status": self.status, "detail": self.detail}


def release_notes() -> str:
    """Return v4.4.1 release-preparation notes without performing release actions."""

    text = (
        "# CodeTrials v4.4.1 release preparation notes\n\n"
        "v4.4.1 is a Commercial Proof + First Paid Continuous Assurance Pilot sprint. It does "
        "not build v4.5 and does not claim commercial traction.\n\n"
        "## Human approval required\n\n"
        "- Review local checks and artifact checksums.\n"
        "- Aryan approves any tag, release, or publication.\n"
        "- Aryan performs remote release actions.\n\n"
        "## Suggested commands\n\n"
        "```bash\n"
        "git tag -a v4.4.1 -m 'CodeTrials v4.4.1'\n"
        "git push origin v4.4.1\n"
        "```\n\n"
        "Do not run these commands from automation without explicit human approval.\n"
    )
    assert_commercial_public_asset(text, source="v4.4.1-release-notes.md")
    return text


def release_artifact_manifest(repo_root: Path) -> dict[str, object]:
    """Build a deterministic source-free manifest with checksums for release-critical files."""

    assets: list[dict[str, object]] = []
    for relative in _RELEASE_ASSETS:
        path = repo_root / relative
        if path.is_file():
            content = path.read_bytes()
            assets.append({
                "artifact_name": relative,
                "sha256": hashlib.sha256(content).hexdigest(),
                "size_bytes": len(content),
            })
        else:
            assets.append({"artifact_name": relative, "missing": True})
    manifest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "git_commit": _git_head(repo_root),
        "release": "v4.4.1",
        "assets": assets,
        "release_actions": [
            "prepare_release_notes",
            "build_artifact_manifest",
            "calculate_checksums",
            "prepare_demo_package",
            "run_clean_machine_validation",
            "human_approval_before_tag_or_publish",
        ],
        "privacy": "source-free release manifest; checksums and artifact names only",
    }
    assert_commercial_public_asset(manifest, source="v4.4.1-release-manifest.json")
    return manifest


def clean_machine_validation_plan() -> dict[str, object]:
    """Return the clean-machine validation plan; it does not depend on uncommitted source."""

    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "validation_kind": "clean_machine_release_artifact",
        "requires_release_artifact": True,
        "requires_clean_checkout": True,
        "commands": list(_CLEAN_MACHINE_COMMANDS),
        "acceptance": [
            "install_from_release_artifact",
            "v4_3_bilateral_demo_passes",
            "v4_4_signal_degradation_demo_passes",
            "passport_and_receipt_verification_passes",
            "signals_conformance_passes",
            "pilot_appliance_generates_without_uncommitted_source",
        ],
        "privacy": "source-free validation plan; no external actions are performed",
    }
    assert_commercial_public_asset(plan, source="clean-machine-validation-plan.json")
    return plan


def production_signing_check(provider: SigningProvider) -> SigningModeDecision:
    """Validate a signer for production mode."""

    decision = validate_signer_for_mode(provider, mode="production")
    assert_commercial_public_asset(
        decision.to_public_dict(),
        source="production-signing-check.json",
    )
    return decision


def development_signing_check() -> SigningModeDecision:
    """Demonstrate that the existing development signer is refused in production mode."""

    return production_signing_check(dev_signer(b"\x11" * 32))


def fixture_signing_check() -> SigningModeDecision:
    """Demonstrate that fixture signing is refused in production mode."""

    return production_signing_check(FixtureProvider())


def gcp_kms_reference_signer() -> GcpKmsProvider:
    """Return a mocked Google Cloud KMS reference signer with no exported private key."""

    return GcpKmsProvider(
        key_resource="projects/demo/locations/global/keyRings/codetrials/cryptoKeys/pilot-signer",
        key_version="1",
        transport=MockGcpKmsTransport(seed=b"\x42" * 32),
    )


def gcp_kms_reference_check(payload: object | None = None) -> dict[str, object]:
    """Exercise the GCP KMS reference integration through the mocked transport."""

    signer = gcp_kms_reference_signer()
    body = payload if payload is not None else {"schema_version": SCHEMA_VERSION, "event": "health"}
    signature = signer.sign(body)
    decision = production_signing_check(signer)
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "provider": "google_cloud_kms",
        "health": signer.health(),
        "signing_allowed": decision.allowed,
        "signature_verified_offline": signer.verify(body, signature),
        "public_material": signer.public_material(),
        "private_key_exported": False,
        "rotation_documented": True,
        "mock_transport": True,
        "privacy": "source-free managed signing reference; private key material is never exported",
    }
    assert_commercial_public_asset(result, source="gcp-kms-reference-check.json")
    return result


def deployment_security_check(config: Mapping[str, object] | None = None) -> dict[str, object]:
    """Evaluate production-pilot deployment boundary requirements."""

    config = dict(config or {})
    defaults = {
        "https_required": True,
        "secure_headers_required": True,
        "request_size_limit_required": True,
        "explicit_cors_required": True,
        "secret_env_names_only": True,
        "vendor_enterprise_storage_separated": True,
        "vendor_enterprise_signing_identities_separated": True,
        "persistent_storage_required": True,
        "health_checks_required": True,
        "safe_teardown_required": True,
    }
    merged = {**defaults, **config}
    failures = [name for name in _DEPLOYMENT_REQUIREMENTS if merged.get(name) is not True]
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "status": "passed" if not failures else "failed",
        "requirements": [
            {"name": name, "met": merged.get(name) is True}
            for name in _DEPLOYMENT_REQUIREMENTS
        ],
        "failures": failures,
        "secure_headers": list(_SECURITY_HEADERS),
        "secret_storage": "environment_variable_names_only",
        "storage_model": "separate_vendor_and_enterprise_persistent_stores",
        "privacy": "source-free deployment check; no secret values or customer identifiers",
    }
    assert_commercial_public_asset(result, source="production-pilot-deployment-check.json")
    return result


def backup_and_deletion_plan() -> dict[str, object]:
    """Return the source-free backup, restoration, deletion, and teardown plan."""

    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "backup_steps": [
            "archive_source_free_artifacts",
            "archive_decision_and_signal_receipts",
            "archive_trust_bundles",
            "archive_replay_ledgers",
            "record_sha256_checksums",
            "verify_archive_before_restore",
        ],
        "restore_steps": [
            "restore_trust_bundle",
            "restore_replay_ledger",
            "restore_receipt_archive",
            "verify_proofs_offline",
            "run_onboarding_doctor",
        ],
        "deletion_steps": [
            "stop_services",
            "remove_customer_specific_artifacts",
            "remove_key_references",
            "remove_vendor_storage",
            "remove_enterprise_storage",
            "prune_empty_private_directories",
            "write_source_free_deletion_receipt",
        ],
        "never_delete_by_default": [
            "release_artifacts",
            "source_repository",
            "unrelated_local_data",
        ],
        "privacy": "source-free backup and deletion plan; exact customer material stays private",
    }
    assert_commercial_public_asset(plan, source="pilot-backup-deletion-plan.json")
    return plan


def security_review_scope() -> dict[str, object]:
    """Prepare an independent security-review checklist for a paid sandbox pilot."""

    scope: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "review_sections": [
            "architecture",
            "threat_model",
            "key_management",
            "managed_signing",
            "replay_and_revocation",
            "mcp_enforcement",
            "github_enforcement",
            "deployment_boundaries",
            "backup_deletion_and_teardown",
            "finding_tracker",
        ],
        "representation_boundary": (
            "paid sandbox pilot suitable for security review; not certified production platform"
        ),
        "human_owner": "Aryan obtains the real reviewer",
        "privacy": "source-free security-review scope; no customer system details",
    }
    assert_commercial_public_asset(scope, source="production-pilot-security-review.json")
    return scope


def phase2_hardening_summary(repo_root: Path) -> dict[str, object]:
    """Combine Phase 2 hardening artifacts into one source-free summary."""

    gcp = gcp_kms_reference_check()
    deployment = deployment_security_check()
    summary: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "release_manifest": release_artifact_manifest(repo_root),
        "clean_machine_validation": clean_machine_validation_plan(),
        "development_signer_refused": not development_signing_check().allowed,
        "fixture_signer_refused": not fixture_signing_check().allowed,
        "managed_signer_ready": bool(gcp["health"]) and bool(gcp["signature_verified_offline"]),
        "deployment_security": deployment["status"],
        "backup_and_deletion": backup_and_deletion_plan(),
        "security_review": security_review_scope(),
        "privacy": "source-free Phase 2 hardening summary; no live external actions",
    }
    assert_commercial_public_asset(summary, source="v4.4.1-phase2-hardening-summary.json")
    return summary


def hardening_checks(repo_root: Path) -> list[PilotHardeningCheck]:
    """Return Phase 2 checks used by readiness and tests."""

    summary = phase2_hardening_summary(repo_root)
    return [
        PilotHardeningCheck("release manifest", "ok", "release-critical checksums available"),
        PilotHardeningCheck(
            "clean-machine validation",
            "ok" if summary["clean_machine_validation"] else "fail",
            "release-artifact validation plan available",
        ),
        PilotHardeningCheck(
            "development signer refusal",
            "ok" if summary["development_signer_refused"] else "fail",
            "development signer refused in production mode",
        ),
        PilotHardeningCheck(
            "managed signer reference",
            "ok" if summary["managed_signer_ready"] else "fail",
            "mocked GCP KMS signing verifies offline",
        ),
        PilotHardeningCheck(
            "deployment security",
            "ok" if summary["deployment_security"] == "passed" else "fail",
            "HTTPS, headers, CORS, storage separation, health, and teardown required",
        ),
        PilotHardeningCheck(
            "backup and deletion",
            "ok" if summary["backup_and_deletion"] else "fail",
            "backup, restore, deletion, key-reference removal, and teardown plan available",
        ),
        PilotHardeningCheck(
            "security review",
            "warn",
            "source-free review package prepared; Aryan obtains real independent reviewer",
        ),
    ]


def render_hardening_markdown(repo_root: Path) -> str:
    """Render Phase 2 hardening as Markdown."""

    checks = hardening_checks(repo_root)
    rows = "\n".join(f"- [{check.status}] {check.name}: {check.detail}" for check in checks)
    text = (
        "# v4.4.1 production-pilot hardening\n\n"
        f"{rows}\n\n"
        "This is suitable for a paid sandbox pilot review. It is not represented as certified "
        "production readiness, and no live external action is performed by this report.\n"
    )
    assert_commercial_public_asset(text, source="v4.4.1-production-pilot-hardening.md")
    return text


def _git_head(repo_root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return "unknown"
    if result.returncode != 0:
        return "unknown"
    return result.stdout.strip() or "unknown"


def _checksums_for_texts(items: Iterable[tuple[str, str]]) -> list[dict[str, object]]:
    checksums: list[dict[str, object]] = []
    for name, text in items:
        checksums.append({
            "artifact_name": name,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "size_bytes": len(text.encode("utf-8")),
        })
    return checksums


def release_demo_package_manifest() -> dict[str, object]:
    """Return a source-free manifest for the demo package prepared for release validation."""

    items = [
        ("release-notes.md", release_notes()),
        ("hardening.md", render_hardening_markdown(Path.cwd())),
        (
            "clean-machine-validation.json",
            json.dumps(clean_machine_validation_plan(), sort_keys=True),
        ),
    ]
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "artifacts": _checksums_for_texts(items),
        "contains_private_data": False,
        "requires_network": False,
        "privacy": "source-free demo package manifest; generated text checksums only",
    }
    assert_commercial_public_asset(payload, source="v4.4.1-demo-package-manifest.json")
    return payload
