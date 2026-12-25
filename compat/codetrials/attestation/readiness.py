"""Technical and human-commercial readiness for CodeTrials v4.8."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

AttestationReadinessState = Literal[
    "technically_incomplete",
    "fixture_research",
    "attested_runtime_offer_ready",
    "qualified_pilot_pair",
    "paid_attested_runtime_pilot",
    "live_attestation_pilot",
    "annual_integration_proposed",
    "commercially_proven",
    "commercial_validation_failed",
]


@dataclass(frozen=True, slots=True)
class AttestationReadinessCheck:
    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str
    required: bool = True

    def to_public_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
            "required": self.required,
        }


_TECHNICAL_PATHS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("integration", ("docs/v4.8/integration-map.md", "compat/codetrials/attestation/integrations")),
    ("CLI", ("compat/codetrials/attestation/cli.py",)),
    ("storage", ("compat/codetrials/attestation/storage.py",)),
    ("provenance", ("compat/codetrials/attestation/provenance",)),
    ("Runtime Manifest", ("compat/codetrials/attestation/manifests",)),
    ("model identity", ("fixtures/attestation/models/model.json",)),
    ("tool identity", ("fixtures/attestation/tools/tool-bundle.json",)),
    ("configuration identity", ("fixtures/attestation/config/runtime.json",)),
    ("reference values", ("compat/codetrials/attestation/references",)),
    ("endorsements", ("docs/v4.8/reference-values-and-endorsements.md",)),
    ("provider interface", ("compat/codetrials/attestation/providers/models.py",)),
    ("TPM", ("compat/codetrials/attestation/providers/builtin.py",)),
    ("AWS Nitro", ("fixtures/attestation/evidence/aws-nitro.json",)),
    ("Google Cloud", ("fixtures/attestation/evidence/gcp-confidential-vm.json",)),
    ("Azure", ("fixtures/attestation/evidence/azure-confidential.json",)),
    ("SPIFFE and SPIRE", ("compat/codetrials/attestation/providers/cloud.py",)),
    ("NVIDIA GPU", ("fixtures/attestation/evidence/nvidia-gpu.json",)),
    ("composite evidence", ("compat/codetrials/attestation/composite",)),
    ("appraisal policy", ("compat/codetrials/attestation/appraisal",)),
    ("Runtime Attestation Result", ("compat/codetrials/attestation/appraisal/models.py",)),
    ("workload identity", ("compat/codetrials/attestation/identity",)),
    ("key binding", ("docs/v4.8/attested-workload-identity.md",)),
    ("secret release", ("compat/codetrials/attestation/secrets",)),
    ("execution receipts", ("compat/codetrials/attestation/receipts",)),
    ("re-attestation", ("compat/codetrials/attestation/monitoring",)),
    ("drift", ("docs/v4.8/continuous-reattestation.md",)),
    ("Signals", ("compat/codetrials/signals",)),
    ("permit binding", ("compat/codetrials/attestation/integrations/runtime.py",)),
    ("MCP", ("compat/codetrials/attestation/integrations",)),
    ("A2A", ("compat/codetrials/attestation/integrations",)),
    ("GitHub and CI", ("docs/v4.8/attested-gateway-integration.md",)),
    ("HTTP", ("compat/codetrials/attestation/integrations/runtime.py",)),
    ("pilot lab", ("compat/codetrials/attestation/lab",)),
    ("real-cloud reference", ("deploy/attestation/gcp-confidential-vm/main.tf",)),
    ("conformance", ("compat/codetrials/attestation/conformance/suite.py",)),
    ("adversarial", ("compat/codetrials/attestation/conformance/suite.py",)),
    ("performance", ("compat/codetrials/attestation/conformance/performance.py",)),
    ("reliability", ("docs/v4.8/conformance-and-recovery.md",)),
    ("API", ("compat/codetrials/attestation/api.py",)),
    (
        "SDKs",
        (
            "compat/codetrials/attestation/sdk.py",
            "sdk/typescript/src/attestation.ts",
        ),
    ),
    ("verifier", ("compat/codetrials/attestation/verifier.py",)),
    ("frontend", ("frontend/app/attestation/providers/page.tsx",)),
    ("privacy", ("compat/codetrials/attestation/privacy.py",)),
    ("documentation", ("docs/v4.8/release-and-commercialization.md",)),
)

_COMMERCIAL_DEFAULTS: dict[str, object] = {
    "vendor_interviews": 0,
    "enterprise_security_interviews": 0,
    "confidential_computing_partner_interviews": 0,
    "qualified_vendor": False,
    "qualified_enterprise": False,
    "qualified_attestation_environment": False,
    "signed_pilot_scope": False,
    "payment_commitment": False,
    "pilot_started": False,
    "pilot_completed": False,
    "annual_proposal": False,
    "annual_decision": False,
    "reference_permission": False,
    "second_qualified_opportunity": False,
    "commercial_validation_failed": False,
}


def attestation_readiness(repo_root: Path) -> list[AttestationReadinessCheck]:
    checks: list[AttestationReadinessCheck] = []
    for name, relative_paths in _TECHNICAL_PATHS:
        missing = [path for path in relative_paths if not (repo_root / path).exists()]
        checks.append(
            AttestationReadinessCheck(
                name=f"technical: {name}",
                status="fail" if missing else "ok",
                detail=f"missing: {', '.join(missing)}" if missing else "implemented",
            )
        )
    evidence = load_commercial_evidence(repo_root)
    state = commercial_state(evidence)
    checks.append(
        AttestationReadinessCheck(
            name="commercial (human): observed pilot evidence",
            status="ok" if state == "commercially_proven" else "warn",
            detail=state,
            required=False,
        )
    )
    return checks


def readiness_summary(checks: list[AttestationReadinessCheck]) -> dict[str, int]:
    return {
        status: sum(check.status == status for check in checks)
        for status in ("ok", "warn", "fail")
    }


def overall_status(
    repo_root: Path,
    checks: list[AttestationReadinessCheck],
) -> AttestationReadinessState:
    if any(check.status == "fail" and check.required for check in checks):
        return "technically_incomplete"
    return commercial_state(load_commercial_evidence(repo_root))


def load_commercial_evidence(repo_root: Path) -> dict[str, object]:
    """Load private evidence without exposing participant identifiers."""

    path = repo_root / ".codetrials" / "attestation" / "private" / "commercial-evidence.json"
    evidence = dict(_COMMERCIAL_DEFAULTS)
    if not path.is_file() or path.is_symlink():
        return evidence
    try:
        loaded: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return evidence
    if not isinstance(loaded, dict):
        return evidence
    incoming = cast("dict[str, object]", loaded)
    for key, default in _COMMERCIAL_DEFAULTS.items():
        value = incoming.get(key, default)
        if isinstance(default, bool) and isinstance(value, bool):
            evidence[key] = value
        elif isinstance(default, int) and isinstance(value, int) and not isinstance(value, bool):
            evidence[key] = max(0, value)
    return evidence


def commercial_state(evidence: Mapping[str, object]) -> AttestationReadinessState:
    if evidence["commercial_validation_failed"] is True:
        return "commercial_validation_failed"
    if all(
        evidence[key] is True
        for key in (
            "pilot_completed",
            "annual_decision",
            "reference_permission",
            "second_qualified_opportunity",
        )
    ):
        return "commercially_proven"
    if evidence["annual_proposal"] is True:
        return "annual_integration_proposed"
    if evidence["pilot_started"] is True:
        return "live_attestation_pilot"
    if evidence["signed_pilot_scope"] is True and evidence["payment_commitment"] is True:
        return "paid_attested_runtime_pilot"
    if all(
        evidence[key] is True
        for key in (
            "qualified_vendor",
            "qualified_enterprise",
            "qualified_attestation_environment",
        )
    ):
        return "qualified_pilot_pair"
    if (
        int(cast("int", evidence["vendor_interviews"])) >= 5
        and int(cast("int", evidence["enterprise_security_interviews"])) >= 5
        and int(cast("int", evidence["confidential_computing_partner_interviews"])) >= 3
    ):
        return "attested_runtime_offer_ready"
    return "fixture_research"


__all__ = [
    "AttestationReadinessCheck",
    "AttestationReadinessState",
    "attestation_readiness",
    "commercial_state",
    "load_commercial_evidence",
    "overall_status",
    "readiness_summary",
]
