"""Source-free Launch Kit security review package generation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

PACKAGE_FILES: tuple[str, ...] = (
    "README.md",
    "architecture.md",
    "privacy.md",
    "data-handling.md",
    "github-permissions.md",
    "mcp-sensor.md",
    "ci-telemetry.md",
    "proof-model.md",
    "threat-model.md",
    "sample-console-report.html",
    "sample-sensor-report.html",
    "sample-adr-report.html",
    "sample-trust-report.html",
    "sample-proof-verification.json",
    "security-faq.md",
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

FORBIDDEN_PRIVATE_TERMS: tuple[str, ...] = (
    "raw source",
    "raw prompt",
    "raw completion",
    "raw log",
    "raw diff",
    "private key",
    "api key",
    "customer name",
    "developer email",
)


@dataclass(frozen=True, slots=True)
class LaunchSecurityReviewPackage:
    """Generated security review package metadata."""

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


def build_security_review_package(out: Path) -> LaunchSecurityReviewPackage:
    """Write the Launch Kit security review package."""

    out.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for filename, content in _package_content().items():
        path = out / filename
        if isinstance(content, str):
            _write_text(path, content)
        else:
            _write_json(path, content)
        _assert_public_safe(path)
        files.append(path)
    return LaunchSecurityReviewPackage(
        directory=out,
        files=tuple(files),
        public_safe_summary=(
            "security review package with source-free architecture, privacy, data-handling, "
            "GitHub, MCP, CI, proof, threat-model, sample-report, and FAQ materials"
        ),
    )


def validate_security_review_package(path: Path) -> tuple[str, ...]:
    """Validate required package files and public-safe claims."""

    issues: list[str] = []
    if not path.exists():
        return (f"security review package does not exist: {path}",)
    if not path.is_dir():
        return (f"security review package path is not a directory: {path}",)
    for filename in PACKAGE_FILES:
        file_path = path / filename
        if not file_path.is_file():
            issues.append(f"missing required file: {filename}")
            continue
        try:
            _assert_public_safe(file_path)
        except ValueError as error:
            issues.append(str(error))
    return tuple(issues)


def _package_content() -> dict[str, str | dict[str, object]]:
    return {
        "README.md": _readme(),
        "architecture.md": _architecture(),
        "privacy.md": _privacy(),
        "data-handling.md": _data_handling(),
        "github-permissions.md": _github_permissions(),
        "mcp-sensor.md": _mcp_sensor(),
        "ci-telemetry.md": _ci_telemetry(),
        "proof-model.md": _proof_model(),
        "threat-model.md": _threat_model(),
        "sample-console-report.html": _sample_report("console"),
        "sample-sensor-report.html": _sample_report("sensor"),
        "sample-adr-report.html": _sample_report("adr"),
        "sample-trust-report.html": _sample_report("trust"),
        "sample-proof-verification.json": _sample_proof_verification(),
        "security-faq.md": _security_faq(),
    }


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash_payload(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return sha256(payload.encode("utf-8")).hexdigest()


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, payload: dict[str, object]) -> None:
    _write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def _assert_public_safe(path: Path) -> None:
    text = path.read_text(encoding="utf-8").lower()
    claim_hits = [claim for claim in FORBIDDEN_CLAIMS if claim in text]
    if claim_hits:
        raise ValueError(f"{path.name} contains unsupported claim(s): {', '.join(claim_hits)}")
    private_hits = [term for term in FORBIDDEN_PRIVATE_TERMS if term in text]
    if private_hits:
        raise ValueError(f"{path.name} contains private-data wording: {', '.join(private_hits)}")


def _readme() -> str:
    return """# CodeTrials Launch Kit security review package

This package is for design-partner security and platform review before a local CodeTrials
assessment or pilot. It is source-free: reviewers get architecture, privacy, permission,
telemetry, proof, threat-model, and sample-output materials without source code, prompts, logs,
diffs, secrets, repository identifiers, or customer identifiers.

This package is not a certification, external audit, legal opinion, compliance attestation, or
security guarantee. It is review material for deciding whether a scoped local assessment or pilot
is appropriate.

## Contents

- Architecture and trust boundaries for the Launch Kit assessment workflow.
- Privacy and data-handling commitments for buyer-facing artifacts.
- GitHub, MCP, and CI permission explanations.
- Proof model and threat model notes.
- Sample-only report shapes for Console, Sensor, ADR, and Trust surfaces.
- Security FAQ for reviewers and procurement teams.
"""


def _architecture() -> str:
    return """# Architecture

The Launch Kit packages existing CodeTrials surfaces into a buyer review flow. Inputs are existing
local artifacts from Console, Pilot Runtime, Sensor, Gateway, ADR, Red Team, Trust Center, proof,
dashboard, API, SDK, and demo systems. The Launch layer summarizes and packages those materials;
it does not run agents, host data, or create a new security engine.

Artifacts stay local by default. Buyer-facing outputs use categories, counts, statuses, hashes,
evidence freshness, limitations, and recommendations. Worktrees and local directories organize
evidence, but they are not a security sandbox for untrusted commands.
"""


def _privacy() -> str:
    return """# Privacy

Launch Kit review materials are source-free and prompt-free. Generated packages are designed to
exclude source code, prompts, completions, logs, diffs, secrets, repository names, private paths,
person names, emails, URLs, and customer identifiers.

Where evidence exists, Launch Kit materials link to artifact hashes and file categories rather than
copying sensitive artifact content. If private-data patterns are detected in source artifacts,
generated summaries should warn reviewers without repeating the matched value.
"""


def _data_handling() -> str:
    return """# Data handling

Data minimization happens before buyer-facing packaging. Launch Kit commands read local artifact
directories and write source-free Markdown, JSON, and HTML outputs. The package does not upload
data, call external APIs, or create SaaS accounts.

Operators control where package files are stored and shared. If a design partner requires a deeper
review, share the exact generated files plus command history and avoid copying sensitive local
artifacts into buyer-facing folders.
"""


def _github_permissions() -> str:
    return """# GitHub permissions

Launch Kit materials can describe GitHub App posture without generating credentials. For design
partner review, the expected posture is least-privilege and observe-first:

- Read repository metadata needed for evaluation context.
- Read pull-request, issue, workflow, and check metadata only when those surfaces are in scope.
- Avoid write permissions unless a separately approved workflow explicitly requires them.
- Do not include installation secrets, signing material, or credentials in generated packages.

Reviewers should confirm the final manifest against their own organization policy before
installation.
"""


def _mcp_sensor() -> str:
    return """# MCP sensor

MCP review focuses on tool identity, allowed server categories, source-free telemetry, and
attestation expectations. The Launch Kit package explains the intended posture:

- Observe tool-call categories, permission buckets, risk levels, and decision reasons.
- Do not persist tool inputs, tool outputs, prompts, completions, secrets, or customer data.
- Require authentication and attestation before moving from fixture review to live pilots.
- Treat worktree isolation as organization of evidence, not a containment boundary.
"""


def _ci_telemetry() -> str:
    return """# CI telemetry

CI telemetry should be source-free. Generated review material is limited to workflow categories,
status, check, workflow, duration, and policy buckets, hashes, and reason codes.

The Launch Kit does not need CI write access for review packaging. If CI gating is later enabled,
use a separately reviewed workflow with minimal permissions and unconditional artifact upload for
reports.
"""


def _proof_model() -> str:
    return """# Proof model

Proof artifacts provide tamper-evident references to generated evidence. The package includes a
sample verification shape only. A real assessment should generate fresh proofs from local artifacts
and verify them before sharing results.

Proofs should identify artifact hashes, verification status, timestamps, and limitations. They
should not claim third-party assurance or production readiness by themselves.
"""


def _threat_model() -> str:
    return """# Threat model

## In scope

- Sensitive artifact content accidentally copied into buyer-facing packages.
- Overbroad GitHub App or CI permissions during pilot setup.
- MCP tool telemetry exposing request or response bodies.
- Reports overstating readiness, compliance, or security posture.
- Stale or missing evidence presented without clear warnings.

## Current controls

- Source-free package generation.
- Explicit forbidden-data expectations.
- Artifact hashes instead of evidence content where possible.
- Security FAQ, permission notes, proof model, and threat model included in every package.
- Clear limitations and sample-only labels.

## Limits

This package does not provide hosted infrastructure controls, authentication, billing controls,
container isolation, legal advice, or third-party assurance.
"""


def _sample_report(name: str) -> str:
    title = name.upper()
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Sample {title} report</title></head>
<body>
  <h1>Sample {title} report</h1>
  <p>This sample demonstrates report shape only. It contains no source code, prompts, completions,
  logs, diffs, secrets, repository identifiers, or customer identifiers.</p>
  <ul>
    <li>Status: sample-only</li>
    <li>Privacy: source-free</li>
    <li>Next step: generate a fresh local report for the scoped buyer assessment.</li>
  </ul>
</body>
</html>
"""


def _sample_proof_verification() -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "3.0",
        "kind": "launch_sample_proof_verification",
        "created_at": _now(),
        "sample_only": True,
        "verified": True,
        "artifact_count": 4,
        "artifact_hashes": [
            _hash_payload(["sample-console-report", "source-free"]),
            _hash_payload(["sample-sensor-report", "source-free"]),
            _hash_payload(["sample-adr-report", "source-free"]),
            _hash_payload(["sample-trust-report", "source-free"]),
        ],
        "limitations": [
            "sample verification shape only",
            "generate fresh proofs for an actual assessment or pilot",
            "not a certification, audit, or legal attestation",
        ],
    }
    payload["verification_hash"] = _hash_payload(payload)
    return payload


def _security_faq() -> str:
    return """# Security FAQ

## Does Launch Kit require source code?

No. The design-partner review flow is source-free and uses categories, hashes, statuses, summaries,
limitations, and recommendations.

## Does the package include prompts or logs?

No. Generated review materials should exclude prompts, completions, terminal output, logs, diffs,
secrets, private paths, repository identifiers, names, emails, URLs, and customer identifiers.

## What GitHub access is expected?

The recommended review posture is least-privilege and observe-first. Write access should be added
only for a separately approved workflow.

## How is MCP handled?

MCP evidence should use tool categories, server categories, permission buckets, risk levels,
attestation status, and decision reasons. Tool inputs and outputs should not be persisted in
buyer-facing materials.

## How is CI handled?

CI review uses source-free status, check, workflow, duration, and policy buckets. Generated
packages do not require CI write access.

## Does this prove compliance or production readiness?

No. It is a review package for scoping a local assessment or pilot. Reviewers should verify the
current environment, controls, and generated evidence before approving broader use.
"""
