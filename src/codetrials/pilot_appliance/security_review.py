"""Security review package (Phase 17).

Generates the source-free security review package a buyer's security team needs to approve a pilot:
architecture, data handling, privacy model, no-source-code/no-raw-artifact policies, local
deployment, secrets handling, retention/deletion, least-privilege GitHub permissions, webhook
verification, MCP/CI/scanner handling, proof model, threat model, and a checklist. It makes no
compliance, certification, customer, revenue, or ROI claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance.common import hash_obj
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    contained_output_path,
)

SCHEMA_VERSION = "1.0"


def _readme() -> str:
    return (
        "# CodeTrials — security review package (local_demo)\n\n"
        "This package helps a buyer's security team review CodeTrials before a pilot. Everything "
        "is source-free: CodeTrials renders categories, buckets, hashes, reason codes, signatures "
        "only. It makes no compliance, certification, customer, revenue, or ROI claims.\n\n"
        "See `security-review-checklist.md` to walk the review, and `faq.md` for common "
        "questions.\n")


def _doc(title: str, body: str) -> str:
    return f"# {title}\n\n{body}\n"


def _documents() -> dict[str, str]:
    return {
        "README.md": _readme(),
        "architecture-overview.md": _doc(
            "Architecture overview",
            "CodeTrials runs locally as a self-hosted appliance (backend + frontend via Docker "
            "Compose). It orchestrates the existing v3.x proof systems and stores only source-free "
            "artifacts in a local volume. There is no hosted SaaS and no multi-tenant cloud."),
        "data-handling.md": _doc(
            "Data handling",
            "CodeTrials processes evidence to derive source-free categories, buckets, and hashes. "
            "It does not retain source code, diffs, prompts, completions, logs, traces, or tool "
            "inputs/outputs. Public artifacts contain categories, buckets, hashes, reason codes, "
            "and signatures only."),
        "source-free-privacy-model.md": _doc(
            "Source-free privacy model",
            "Every public artifact passes a recursive privacy guard that rejects raw connector "
            "payloads, webhook URLs, destination identifiers, secrets, tokens, private keys, "
            "emails, usernames, org/repo/branch names, URLs, and file paths, plus fake "
            "customer/revenue/ROI/compliance claims."),
        "no-source-code-policy.md": _doc(
            "No source code policy",
            "CodeTrials never stores source code. It reasons over source-free evidence and hashes "
            "only."),
        "no-raw-prompt-log-diff-policy.md": _doc(
            "No raw prompt/log/diff policy",
            "CodeTrials never stores raw prompts, completions, logs, traces, or diffs. It records "
            "categories and buckets only."),
        "local-deployment-model.md": _doc(
            "Local deployment model",
            "The pilot appliance is self-hosted via Docker Compose. Artifacts stay in a local "
            "volume. Lifecycle commands are dry-run by default and confirm-gated; there is no "
            "background daemon."),
        "secrets-handling.md": _doc(
            "Secrets handling",
            "Secrets are referenced by environment-variable name only. CodeTrials never reads, "
            "prints, or persists secret values, and never embeds secrets in the compose file."),
        "retention-deletion-policy.md": _doc(
            "Retention and deletion policy",
            "All artifacts are local. `codetrials pilot-appliance clean --confirm` and "
            "`codetrials assessment clean --confirm` delete the local stores. There is no remote "
            "retention."),
        "github-permissions.md": _doc(
            "GitHub permissions",
            "The GitHub App requests least-privilege, read-oriented permissions needed to derive "
            "source-free change evidence. Permissions are explainable and scoped; no write access "
            "is required for assessment."),
        "webhook-verification.md": _doc(
            "Webhook verification",
            "Webhooks are verified with an HMAC signature using a secret referenced by an "
            "env-variable name. Payloads are normalized into source-free change records; raw "
            "payloads are not stored."),
        "mcp-handling.md": _doc(
            "MCP handling",
            "MCP tool/server trust is evaluated from source-free descriptors and verdict buckets. "
            "No tool inputs/outputs are retained."),
        "ci-handling.md": _doc(
            "CI handling",
            "CI events are normalized into source-free check/run records. No logs or terminal "
            "output are stored."),
        "scanner-evidence-handling.md": _doc(
            "Scanner evidence handling",
            "Scanner results are reduced to presence and status buckets. Raw scanner output is not "
            "retained."),
        "proof-model.md": _doc(
            "Proof model",
            "Each subsystem and the assessment produce an HMAC-signed proof over source-free "
            "artifact hashes, verified generically. A proof attests recorded evidence, not global "
            "runtime safety."),
        "threat-model.md": _doc(
            "Threat model",
            "The primary risk is leaking private data into a public artifact. The privacy guard "
            "runs before any artifact is persisted or served and is enforced by automated tests. "
            "Live connectors and lifecycle actions are dry-run/confirm-gated with no live calls in "
            "tests."),
        "subprocessor-none-local-mode.md": _doc(
            "Subprocessors (none in local mode)",
            "In local self-hosted mode there are no subprocessors: no data leaves your "
            "infrastructure."),
        "faq.md": _doc(
            "FAQ",
            "Q: Does CodeTrials see our source code? A: No. Q: Is data sent to a cloud? A: No, "
            "local self-hosted mode keeps everything local. Q: Are there compliance "
            "certifications? A: No certification claims are made; this package documents the "
            "privacy model so your "
            "team can review it directly."),
        "security-review-checklist.md": _doc(
            "Security review checklist",
            "- [ ] Confirm source-free privacy model\n"
            "- [ ] Confirm no source code / raw prompts / logs / diffs stored\n"
            "- [ ] Confirm local deployment and no subprocessors in local mode\n"
            "- [ ] Confirm secrets are env-name references only\n"
            "- [ ] Confirm least-privilege GitHub permissions\n"
            "- [ ] Confirm webhook signature verification\n"
            "- [ ] Confirm retention/deletion is local and operator-controlled\n"
            "- [ ] Confirm proof model attests recorded evidence, not global safety\n"),
    }


def build_package_manifest(*, label: str = "local_demo") -> dict[str, object]:
    """Return a source-free manifest describing the package documents and a package hash."""
    documents = _documents()
    manifest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "document_count": len(documents),
        "document_names": sorted(documents),
        "reason_codes": ["ASSESSMENT_SECURITY_REVIEW_READY"],
        "limitations": [
            "package_is_source_free_and_makes_no_compliance_or_certification_claims",
        ],
    }
    manifest["security_review_package_hash"] = hash_obj(
        {k: v for k, v in manifest.items() if k != "security_review_package_hash"})
    return manifest


def write_package(out: Path, *, label: str = "local_demo") -> Path:
    """Write the source-free security review package to ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    documents = _documents()
    for name, text in documents.items():
        assert_pilot_public_artifact(text, source=name)
        path = contained_output_path(out, out / name)
        path.write_text(text, encoding="utf-8")
    manifest = build_package_manifest(label=label)
    assert_pilot_public_artifact(manifest, source="manifest.json")
    (contained_output_path(out, out / "manifest.json")).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out
