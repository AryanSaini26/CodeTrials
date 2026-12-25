"""Security review package generator for the Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from codetrials.pilot.github_app import build_manifest
from codetrials.pilot.runtime_store import default_privacy_policy, pilot_latest, public_safe
from codetrials.pilot.telemetry_schema import build_schema

PACKAGE_FILES: tuple[str, ...] = (
    "README.md",
    "architecture.md",
    "deployment.md",
    "privacy.md",
    "data-handling.md",
    "permissions.md",
    "github-app-manifest.json",
    "telemetry-schema.json",
    "privacy-policy.yaml",
    "threat-model.md",
    "sample-pilot-report.html",
    "sample-proof.json",
    "security-faq.md",
    "pilot-runbook.md",
)

FORBIDDEN_CLAIMS: tuple[str, ...] = (
    "soc 2 certified",
    "iso certified",
    "production proven",
    "guaranteed secure",
    "zero risk",
    "customer verified",
    "auditor approved",
)


@dataclass(frozen=True, slots=True)
class SecurityReviewPackage:
    directory: Path
    files: tuple[Path, ...]
    public_safe_summary: str

    def to_dict(self) -> dict[str, object]:
        return {
            "directory": str(self.directory),
            "files": [str(path) for path in self.files],
            "file_count": len(self.files),
            "public_safe_summary": self.public_safe_summary,
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, payload: dict[str, object]) -> None:
    _write(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _assert_no_forbidden_claims(path: Path) -> None:
    text = path.read_text(encoding="utf-8").lower()
    found = [claim for claim in FORBIDDEN_CLAIMS if claim in text]
    if found:
        raise ValueError(f"{path.name} contains unsupported claim(s): {', '.join(found)}")


def _readme() -> str:
    return """# CodeTrials Production Pilot Runtime security review package

This package is for a design-partner security/platform review of the local-first pilot runtime.
It is source-free by design: the package uses configs, schemas, buckets, hashes, reason codes, and
sample artifacts rather than source code, raw prompts, raw logs, raw diffs, secrets, or customer
identifiers.

This is not a certification, audit report, legal opinion, compliance attestation, or production
security guarantee. Reviewers should treat the materials as implementation evidence for an
observe-first pilot and ask for environment-specific validation before production use.

## Contents

- Architecture, deployment, data-handling, permissions, privacy, and threat-model notes.
- The least-privilege GitHub App manifest template.
- The source-free telemetry schema and privacy policy.
- Sample-only pilot report and proof artifacts for review of output shape.
- A runbook and FAQ for pilot operators.
"""


def _architecture() -> str:
    return """# Architecture

The pilot runtime is local-first. Managed files live under `.codetrials/pilot/latest/`.
Connectors ingest GitHub, MCP, CI, and agent-session fixtures or approved source-free inputs.
Normalization reduces those inputs to categories, buckets, hashes, decisions, reason codes, and
risk levels before downstream Gateway, ADR, Trust, and reporting flows consume them.

The current milestone is observe-first: worktrees and local files provide isolation and evidence
organization, not a security sandbox for untrusted commands.
"""


def _deployment() -> str:
    return """# Deployment

The default pilot deployment is local and repository-scoped:

1. `codetrials pilot init --out .codetrials/pilot/latest`
2. Validate the generated config, privacy policy, GitHub App manifest, webhook state, MCP sensor
   config, CI connector fixture, and telemetry schema.
3. Run health and onboarding checks before sharing pilot evidence.

Docker, hosted SaaS, authentication, billing, cloud runners, and automated PR comments remain
outside this pilot package unless separately enabled in a later milestone.
"""


def _privacy() -> str:
    return """# Privacy

The pilot privacy profile is source-free. Forbidden content includes source code, raw diffs, raw
prompts, raw completions, terminal output, raw logs, secrets, private repository names, private
paths, customer identifiers, developer identifiers, emails, and URLs.

Downstream artifacts should contain only public-safe categories, buckets, hashes, reason codes,
freshness, counts, and verification status.
"""


def _data_handling() -> str:
    return """# Data handling

Data minimization happens before persistence. Connector outputs are normalized into a shared
telemetry contract. Event stores use hash-chain verification and privacy checks. Reports and
feeds should not include raw operational payloads.

Retention is local to the repository unless an operator explicitly copies artifacts elsewhere.
Reviewers should verify file ownership, retention expectations, and access controls in their own
environment before live pilots.
"""


def _permissions() -> str:
    return """# Permissions

The included GitHub App manifest uses observe-first permissions. Private keys are not generated or
stored by this package. Operators should create installation credentials in their own GitHub org
and rotate them according to their security policy.

MCP and CI integrations are represented as source-free telemetry connectors. The default posture is
to observe and bucket activity rather than mutate production systems.
"""


def _threat_model() -> str:
    return """# Threat model

## In scope

- Accidental persistence of raw prompts, logs, diffs, paths, names, source, or secrets.
- Overbroad GitHub App permissions during pilot setup.
- MCP tool telemetry containing sensitive request/response bodies.
- CI telemetry exposing raw logs or workflow internals.
- Downstream reports overstating readiness or certification status.

## Current mitigations

- Source-free privacy policy and telemetry schema.
- Privacy checks before downstream use.
- Hash-only event store evidence.
- Explicit health, onboarding, and readiness summaries.
- Sample artifacts clearly marked as samples.

## Limits

This package does not provide Docker isolation, SaaS hosting controls, SSO, billing controls,
formal audit evidence, or a legal compliance opinion.
"""


def _security_faq() -> str:
    return """# Security FAQ

## Does the pilot require source code upload?

No. The intended pilot path uses source-free telemetry: categories, buckets, hashes, reason codes,
counts, and freshness only.

## Does this package prove compliance?

No. It is a review package for a local pilot, not a certification or third-party audit artifact.

## Are secrets included?

No. Secrets and secret-like values are forbidden by policy and should be rejected before
persistence or sharing.

## Can this mutate production systems?

The pilot package describes observe-first behavior. Any production mutation should be separately
approved, configured, and reviewed by the operator.
"""


def _runbook() -> str:
    return """# Pilot runbook

1. Initialize runtime storage with `codetrials pilot init`.
2. Validate config, privacy policy, telemetry schema, and integration fixtures.
3. Generate onboarding and health summaries.
4. Normalize telemetry and store privacy-preserving events.
5. Refresh Gateway, ADR, and Trust feeds.
6. Generate pilot report and proof artifacts.
7. Share this security review package plus current health/readiness outputs.
8. Record reviewer questions and update the pilot plan before any production expansion.
"""


def _sample_report() -> str:
    return """<!doctype html>
<html><head><meta charset="utf-8"><title>Sample pilot report</title></head>
<body>
<h1>Sample Production Pilot Runtime report</h1>
<p>This sample shows report structure only. It contains no customer data, source code, prompts,
logs, raw diffs, secrets, or certification claims.</p>
<ul>
  <li>Deployment status: sample</li>
  <li>Privacy status: source-free policy expected</li>
  <li>Next step: run live health, report, and proof commands for the actual pilot.</li>
</ul>
</body></html>
"""


def _sample_proof(repo_root: Path) -> dict[str, object]:
    latest = pilot_latest(repo_root)
    payload: dict[str, object] = {
        "schema_version": "2.7",
        "kind": "sample_pilot_proof",
        "created_at": _now(),
        "pilot_latest": str(latest),
        "status": "sample_only",
        "artifact_hash": _hash(["sample_pilot_proof", str(latest)]),
        "public_safe_summary": "sample proof shape only; generate a live proof for pilot evidence",
        "limitations": [
            "not a certification",
            "not an audit report",
            "not evidence of customer deployment",
        ],
    }
    if not public_safe(payload):  # pragma: no cover - defensive
        raise ValueError("sample pilot proof contains forbidden private fields")
    return payload


def build_security_review_package(repo_root: Path, out: Path) -> SecurityReviewPackage:
    """Write a source-free security review package."""
    out.mkdir(parents=True, exist_ok=True)
    files: dict[str, str | dict[str, object]] = {
        "README.md": _readme(),
        "architecture.md": _architecture(),
        "deployment.md": _deployment(),
        "privacy.md": _privacy(),
        "data-handling.md": _data_handling(),
        "permissions.md": _permissions(),
        "github-app-manifest.json": build_manifest("observe-only"),
        "telemetry-schema.json": build_schema(),
        "privacy-policy.yaml": default_privacy_policy(),
        "threat-model.md": _threat_model(),
        "sample-pilot-report.html": _sample_report(),
        "sample-proof.json": _sample_proof(repo_root),
        "security-faq.md": _security_faq(),
        "pilot-runbook.md": _runbook(),
    }
    written: list[Path] = []
    for name in PACKAGE_FILES:
        target = out / name
        payload = files[name]
        if isinstance(payload, dict):
            _write_json(target, payload)
        else:
            _write(target, payload)
        _assert_no_forbidden_claims(target)
        written.append(target)
    result = SecurityReviewPackage(
        directory=out,
        files=tuple(written),
        public_safe_summary=(
            f"security review package with {len(written)} source-free artifact(s)"
        ),
    )
    if not public_safe(result.to_dict()):  # pragma: no cover - defensive
        raise ValueError("security review package summary contains forbidden private fields")
    return result
