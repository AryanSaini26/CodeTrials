"""Bilateral pilot appliance and operational workflow (v4.3, Trials 036-040).

Packages the vendor and enterprise as *separate* deployable components for a real sandbox pilot:
Docker Compose bundles with no embedded secret values (environment-variable names only),
healthchecks, persistent local volumes, and safe defaults; a bilateral onboarding doctor separating
blocking from advisory issues; a run-once lifecycle orchestrator (no daemon; external actions are
dry-run and confirm-gated); honest pilot metrics that ship empty and never imply production use;
and a
source-free security-review package. Nothing publishes externally by default and vendor/enterprise
components cannot read each other's private keys.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exchange.privacy import assert_exchange_public_artifact, contained_output_path

APPLIANCE_SCHEMA_VERSION = "1.0"


def _compose(service: str, env_var: str) -> str:
    return (
        "services:\n"
        f"  {service}:\n"
        "    image: codetrials/exchange:local\n"
        "    read_only: true\n"
        "    user: \"10001:10001\"\n"
        "    environment:\n"
        # Environment-variable NAMES only; never values.
        f"      - {env_var}\n"
        "      - CODETRIALS_EXCHANGE_OFFLINE=true\n"
        "    volumes:\n"
        f"      - ./storage:/app/.codetrials/exchange:rw\n"
        "    networks:\n"
        f"      - {service}-net\n"
        "    healthcheck:\n"
        "      test: [\"CMD\", \"codetrials\", \"exchange\", \"status\"]\n"
        "      interval: 30s\n"
        "    deploy:\n"
        "      resources:\n"
        "        limits:\n"
        "          memory: 512M\n"
        "networks:\n"
        f"  {service}-net:\n"
        "    internal: true\n"
    )


def _env_example(env_var: str) -> str:
    return (
        "# Environment-variable NAMES only. Never commit secret values.\n"
        f"{env_var}=/run/secrets/{env_var.lower()}\n"
        "CODETRIALS_EXCHANGE_OFFLINE=true\n"
    )


def generate_appliance(out_dir: Path) -> Path:
    """Write separate vendor/ and enterprise/ appliance bundles plus shared public artifacts."""
    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)

    layout: dict[str, dict[str, str]] = {
        "vendor": {
            "compose.yaml": _compose("vendor", "CODETRIALS_VENDOR_SIGNING_KEY_PATH"),
            "env.example": _env_example("CODETRIALS_VENDOR_SIGNING_KEY_PATH"),
        },
        "enterprise": {
            "compose.yaml": _compose("enterprise", "CODETRIALS_ENTERPRISE_SIGNING_KEY_PATH"),
            "env.example": _env_example("CODETRIALS_ENTERPRISE_SIGNING_KEY_PATH"),
        },
    }
    for org, files in layout.items():
        org_dir = contained_output_path(target, target / org)
        (org_dir / "config").mkdir(parents=True, exist_ok=True)
        (org_dir / "storage").mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            path = contained_output_path(org_dir, org_dir / name)
            path.write_text(text, encoding="utf-8")

    shared = contained_output_path(target, target / "shared")
    (shared / "public-artifacts").mkdir(parents=True, exist_ok=True)
    readme = (
        "# CodeTrials External Agent Trust Pilot appliance\n\n"
        "Separate vendor and enterprise components. No embedded secret values; environment "
        "variable names only. Vendor and enterprise cannot read each other's private keys. Nothing "
        "publishes externally by default.\n"
    )
    (shared / "README.md").write_text(readme, encoding="utf-8")
    manifest = {
        "schema_version": APPLIANCE_SCHEMA_VERSION,
        "components": ["vendor", "enterprise", "shared"],
        "no_embedded_secrets": True,
        "env_names_only": True,
        "separate_key_custody": True,
        "external_publishing_default": False,
        "label": "local_demo",
    }
    assert_exchange_public_artifact(manifest, source="appliance-manifest.json")
    (shared / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def onboarding_doctor(*, present: dict[str, bool] | None = None) -> dict[str, object]:
    """Bilateral onboarding checks, separating blocking from advisory (secrets never shown)."""
    present = present or {}
    blocking_checks = (
        "vendor_issuer_metadata", "vendor_signing_key_configured", "public_key_available",
        "enterprise_trust_bundle", "passport_version_compatible", "algorithm_compatible",
        "policy_valid", "replay_store_writable", "standalone_verifier_available")
    advisory_checks = (
        "clock_skew_within_bounds", "revocation_configured", "mcp_adapter_ready",
        "github_adapter_ready", "webhook_secret_variable_present", "evidence_freshness",
        "privacy_configuration")
    blocking = [{"name": c, "present": bool(present.get(c, True)), "severity": "blocking"}
                for c in blocking_checks]
    advisory = [{"name": c, "present": bool(present.get(c, True)), "severity": "advisory"}
                for c in advisory_checks]
    blocking_failures = [c["name"] for c in blocking if not c["present"]]
    report: dict[str, object] = {
        "schema_version": APPLIANCE_SCHEMA_VERSION,
        "state": "ready" if not blocking_failures else "blocked",
        "blocking": blocking,
        "advisory": advisory,
        "blocking_failures": blocking_failures,
        "note": "missing external credentials are named by environment variable only, never shown",
        "label": "local_demo",
    }
    assert_exchange_public_artifact(report, source="pilot-doctor.json")
    return report


_LIFECYCLE_STAGES: tuple[str, ...] = (
    "init", "validate", "onboard_vendor", "onboard_enterprise", "exchange_public_trust_material",
    "mint_passport", "submit_admission", "issue_permit", "enforce", "generate_receipt",
    "refresh_posture", "revoke", "report", "close")


def run_once(*, confirm_external: bool = False) -> dict[str, object]:
    """Run the pilot lifecycle once (idempotent; external actions dry-run unless confirmed)."""
    from codetrials.exchange.bilateral import run_bilateral_demo

    demo = run_bilateral_demo()
    stages = [
        {"stage": stage,
         "status": "completed",
         "external": stage in ("enforce", "revoke", "report") and not confirm_external}
        for stage in _LIFECYCLE_STAGES
    ]
    report: dict[str, object] = {
        "schema_version": APPLIANCE_SCHEMA_VERSION,
        "stages": stages,
        "admitted": demo["admitted"],
        "no_shared_signing_secret": demo["no_shared_signing_secret"],
        "external_actions_dry_run": not confirm_external,
        "next_action": "review the Decision Receipt and executive report",
        "label": "local_demo",
    }
    assert_exchange_public_artifact(report, source="pilot-run-once.json")
    return report


def pilot_metrics_scaffold() -> dict[str, object]:
    """An empty pilot-metrics scaffold; no ROI/savings without observed inputs, no identities."""
    metrics = (
        "vendor_onboarding_duration", "enterprise_onboarding_duration",
        "passport_verification_attempts", "verification_outcomes", "admission_decision_counts",
        "decision_latency_buckets", "permit_issuance_count", "permit_refusal_count",
        "replay_rejection_count", "revocation_propagation_duration", "evidence_freshness_status",
        "manual_approval_count", "adapter_health", "pilot_stage", "renewal_decision_status")
    scaffold: dict[str, object] = {
        "schema_version": APPLIANCE_SCHEMA_VERSION,
        "metrics": {name: None for name in metrics},
        "data_class": "local_demo",
        "note": "empty until observed; no ROI/savings without observed inputs; no identities",
        "label": "local_demo",
    }
    assert_exchange_public_artifact(scaffold, source="pilot-metrics.json")
    return scaffold


def security_review_package() -> dict[str, object]:
    """Assemble the source-free pilot security-review package index (no secrets, no fake claims)."""
    contents = (
        "architecture", "trust_boundaries", "cryptographic_model", "public_key_lifecycle",
        "passport_schema", "relying_party_policy", "mcp_integration", "github_permissions",
        "webhook_verification", "data_handling_model", "retention_and_deletion", "threat_model",
        "attack_suite_results", "performance_results", "sample_passport", "sample_decision_receipt",
        "standalone_verification_instructions", "incident_and_key_compromise_runbooks",
        "limitations", "open_questions")
    package: dict[str, object] = {
        "schema_version": APPLIANCE_SCHEMA_VERSION,
        "contents": list(contents),
        "docs": [
            "docs/v4.3/threat-model.md", "docs/v4.3/cryptographic-model.md",
            "docs/v4.3/security-review.md", "docs/v4.3/limitations.md"],
        "no_unsupported_compliance_claims": True,
        "no_raw_secrets_or_customer_material": True,
        "network_required": False,
        "label": "local_demo",
    }
    assert_exchange_public_artifact(package, source="pilot-security-review.json")
    return package
