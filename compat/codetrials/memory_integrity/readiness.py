"""Honest technical and commercial readiness reporting for v5.1."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

TECHNICAL_SECTIONS: tuple[str, ...] = (
    "Integration",
    "CLI",
    "Storage",
    "Memory Objects",
    "Origins",
    "Provenance",
    "Authority",
    "Influence levels",
    "Temporal validity",
    "Contradictions",
    "Causal consistency",
    "Write Guard",
    "Retrieval Guard",
    "Context Packs",
    "Memory transactions",
    "Shared memory",
    "Monitoring",
    "Poisoning",
    "Extraction",
    "Impact analysis",
    "Repair",
    "Selective rollback",
    "Forgetting",
    "Deletion verification",
    "Backend adapters",
    "Interoperability",
    "Transaction binding",
    "Twin properties",
    "Attestation binding",
    "Action Permits",
    "Influence Receipts",
    "Benchmarks",
    "Conformance",
    "Adversarial",
    "Performance",
    "Recovery",
    "APIs",
    "SDKs",
    "Verifier",
    "Frontend",
    "Privacy",
    "Documentation",
)

HUMAN_EVIDENCE: tuple[str, ...] = (
    "five_agent_vendor_interviews",
    "five_enterprise_security_interviews",
    "three_memory_platform_interviews",
    "qualified_workflow",
    "qualified_enterprise",
    "qualified_backend",
    "signed_scope",
    "payment",
    "pilot_started",
    "pilot_completed",
    "annual_proposal",
    "annual_purchase",
    "reference_permission",
    "second_workflow",
)

READINESS_STATES: tuple[str, ...] = (
    "technically_incomplete",
    "fixture_research",
    "memory_security_offer_ready",
    "qualified_memory_pilot",
    "paid_memory_pilot",
    "live_memory_gateway_pilot",
    "annual_integration_proposed",
    "commercially_proven",
    "commercial_validation_failed",
)


class MemoryReadinessReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "5.1"
    state: str
    technical_sections: dict[str, str]
    technical_complete: bool
    human_evidence: dict[str, bool]
    commercial_evidence_complete: bool
    limitations: tuple[str, ...]
    recommended_human_action: str


def readiness_state(
    *, technical_complete: bool, evidence: dict[str, bool]
) -> str:
    """Advance only from explicit technical and human commercial evidence."""

    if evidence.get("commercial_validation_failed", False):
        return "commercial_validation_failed"
    if not technical_complete:
        return "technically_incomplete"
    if (
        evidence.get("annual_purchase", False)
        and evidence.get("reference_permission", False)
        and evidence.get("second_workflow", False)
    ):
        return "commercially_proven"
    if evidence.get("annual_proposal", False):
        return "annual_integration_proposed"
    if evidence.get("pilot_started", False):
        return "live_memory_gateway_pilot"
    if evidence.get("payment", False):
        return "paid_memory_pilot"
    if all(
        evidence.get(name, False)
        for name in (
            "qualified_workflow",
            "qualified_enterprise",
            "qualified_backend",
            "signed_scope",
        )
    ):
        return "qualified_memory_pilot"
    return "memory_security_offer_ready"


def memory_readiness(repo_root: Path) -> MemoryReadinessReport:
    required = (
        repo_root / "compat/codetrials/memory_integrity/api.py",
        repo_root / "compat/codetrials/memory_integrity/sdk.py",
        repo_root / "compat/codetrials/memory_integrity/verifier.py",
        repo_root / "frontend/app/memory/page.tsx",
        repo_root / "docs/v5.1/api-sdk.md",
    )
    complete = all(path.is_file() for path in required)
    evidence = {name: False for name in HUMAN_EVIDENCE}
    return MemoryReadinessReport(
        state=readiness_state(technical_complete=complete, evidence=evidence),
        technical_sections={
            name: "ready" if complete else "incomplete" for name in TECHNICAL_SECTIONS
        },
        technical_complete=complete,
        human_evidence=evidence,
        commercial_evidence_complete=False,
        limitations=(
            "fixture and conformance evidence is not production effectiveness evidence",
            "no customer payment, live deployment, annual purchase, or reference is claimed",
        ),
        recommended_human_action=(
            "Recruit one AI-agent vendor and one enterprise AI-platform or security team for a "
            "paid pilot protecting a persistent-memory workflow that can influence consequential "
            "enterprise actions."
        ),
    )
