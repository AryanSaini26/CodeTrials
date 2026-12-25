"""Trust questionnaire library (Phase 15).

Buyer/security questionnaire profiles. Each question maps to the CodeTrials controls (and their
evidence categories) that answer it. Public-safe: categories only.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.trust.common import hash_obj, make_id
from codetrials.trust.reasons import QUESTIONNAIRE_PROFILES


@dataclass(frozen=True, slots=True)
class Question:
    question_id: str
    question_category: str
    text: str
    controls: tuple[str, ...]


# Shared question bank; profiles select subsets.
_BANK: tuple[Question, ...] = (
    Question("q-agent-inventory", "inventory",
             "Do you maintain an inventory of AI agents with owners?",
             ("agent_inventory_control", "agent_owner_control")),
    Question("q-approved-agents", "governance",
             "Are only approved agent categories allowed to operate?",
             ("approved_agent_control", "gateway_enforcement_control")),
    Question("q-tool-governance", "tools",
             "Are tools and MCP servers inventoried and attested?",
             ("tool_inventory_control", "mcp_attestation_control", "mcp_auth_control")),
    Question("q-credentials", "credentials",
             "Are agent credentials least-privilege and revocable?",
             ("credential_scope_control", "credential_revocation_control")),
    Question("q-dataflow", "data",
             "Are sensitive data flows controlled?",
             ("dataflow_control",)),
    Question("q-human-oversight", "oversight",
             "Do sensitive agent actions require human approval?",
             ("human_approval_control", "workgraph_oversight_control")),
    Question("q-skillchain", "supply_chain",
             "Are skills/playbooks signed and revocable?",
             ("skillchain_signature_control", "skillchain_revocation_control")),
    Question("q-monitoring", "monitoring",
             "Are agent sessions monitored for risky behavior?",
             ("adr_monitoring_control", "incident_response_control")),
    Question("q-redteam", "testing",
             "Are agent controls red-team validated?",
             ("redteam_validation_control",)),
    Question("q-audit", "evidence",
             "Do you maintain an integrity-protected audit log?",
             ("audit_log_integrity_control",)),
    Question("q-proof", "evidence",
             "Is your evidence backed by verifiable proofs?",
             ("proof_verification_control",)),
    Question("q-privacy", "privacy",
             "How is customer/sensitive data prevented from leaving controlled tools?",
             ("dataflow_control", "credential_scope_control")),
)

_PROFILE_QUESTIONS: dict[str, tuple[str, ...]] = {
    "customer-security-review": (
        "q-agent-inventory", "q-approved-agents", "q-credentials", "q-dataflow",
        "q-monitoring", "q-audit", "q-proof"),
    "vendor-risk": (
        "q-agent-inventory", "q-tool-governance", "q-redteam", "q-monitoring", "q-proof"),
    "ai-governance": (
        "q-agent-inventory", "q-approved-agents", "q-human-oversight", "q-monitoring",
        "q-redteam", "q-audit", "q-proof"),
    "privacy-review": ("q-dataflow", "q-credentials", "q-privacy", "q-audit"),
    "regulated-fintech": (
        "q-agent-inventory", "q-approved-agents", "q-credentials", "q-dataflow",
        "q-human-oversight", "q-monitoring", "q-redteam", "q-audit", "q-proof"),
    "internal-board-review": (
        "q-agent-inventory", "q-monitoring", "q-redteam", "q-proof"),
    "security-architecture-review": (
        "q-approved-agents", "q-tool-governance", "q-credentials", "q-dataflow",
        "q-skillchain", "q-human-oversight", "q-monitoring"),
}

_BY_ID = {q.question_id: q for q in _BANK}


def profiles() -> tuple[str, ...]:
    return QUESTIONNAIRE_PROFILES


def generate_questionnaire(profile: str) -> dict[str, object]:
    if profile not in _PROFILE_QUESTIONS:
        raise ValueError(f"unknown profile: {profile}")
    questions = [
        {
            "question_id": q.question_id,
            "question_category": q.question_category,
            "text": q.text,
            "controls": list(q.controls),
        }
        for qid in _PROFILE_QUESTIONS[profile]
        for q in (_BY_ID[qid],)
    ]
    questionnaire: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "trust_questionnaire",
        "profile": profile,
        "question_count": len(questions),
        "questions": questions,
    }
    questionnaire["questionnaire_id"] = make_id("cttrustq", {"profile": profile})
    questionnaire["questionnaire_hash"] = hash_obj(questions)
    return questionnaire
