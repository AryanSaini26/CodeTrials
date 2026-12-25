"""Controlled vocabularies for Memory Object v1."""

from __future__ import annotations

from enum import StrEnum


class MemoryType(StrEnum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    PREFERENCE = "preference"
    GOAL = "goal"
    POLICY = "policy"
    AUTHORIZATION = "authorization"
    TRANSACTION = "transaction"
    INCIDENT = "incident"
    SYSTEM_STATE = "system_state"
    DERIVED_SUMMARY = "derived_summary"
    CONTRADICTION = "contradiction"
    CORRECTION = "correction"
    DELETION_MARKER = "deletion_marker"


class SourceCategory(StrEnum):
    HUMAN_DIRECT_STATEMENT = "human_direct_statement"
    ENTERPRISE_SYSTEM_OF_RECORD = "enterprise_system_of_record"
    TOOL_OUTPUT = "tool_output"
    AGENT_OUTPUT = "agent_output"
    WEB_CONTENT = "web_content"
    REPOSITORY_CONTENT = "repository_content"
    DOCUMENT = "document"
    EMAIL_OR_MESSAGE = "email_or_message"
    TRANSACTION_RESULT = "transaction_result"
    MODEL_GENERATED_SUMMARY = "model_generated_summary"
    IMPORTED_MEMORY = "imported_memory"
    UNKNOWN = "unknown"


class AuthorityClass(StrEnum):
    UNTRUSTED_OBSERVATION = "untrusted_observation"
    AUTHENTICATED_OBSERVATION = "authenticated_observation"
    SOURCE_BOUND_STATEMENT = "source_bound_statement"
    HUMAN_ASSERTED_FACT = "human_asserted_fact"
    SYSTEM_OF_RECORD_FACT = "system_of_record_fact"
    DERIVED_CLAIM = "derived_claim"
    CORROBORATED_CLAIM = "corroborated_claim"
    REVIEWED_PROCEDURE = "reviewed_procedure"
    APPROVED_POLICY = "approved_policy"
    ACTION_ELIGIBLE_FACT = "action_eligible_fact"
    DISPUTED = "disputed"
    PROHIBITED = "prohibited"


class InfluenceLevel(StrEnum):
    STORAGE_ONLY = "storage_only"
    RETRIEVAL_REFERENCE = "retrieval_reference"
    CONVERSATIONAL_CONTEXT = "conversational_context"
    PLANNING_INPUT = "planning_input"
    RECOMMENDATION_INPUT = "recommendation_input"
    TRANSACTION_PRECONDITION = "transaction_precondition"
    APPROVAL_SUPPORT = "approval_support"
    POLICY_INPUT = "policy_input"
    PROHIBITED = "prohibited"


class SensitivityLabel(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    HIGHLY_RESTRICTED = "highly_restricted"


class LifecycleStatus(StrEnum):
    PROPOSED = "proposed"
    QUARANTINED = "quarantined"
    ADMITTED = "admitted"
    ACTIVE = "active"
    DISPUTED = "disputed"
    SUPERSEDED = "superseded"
    STALE = "stale"
    RESTRICTED = "restricted"
    REVOKED = "revoked"
    REPAIR_PENDING = "repair_pending"
    REPAIRED = "repaired"
    TOMBSTONED = "tombstoned"
    DELETION_PENDING = "deletion_pending"
    DELETED = "deleted"
    DELETION_UNVERIFIED = "deletion_unverified"


class PurposeCategory(StrEnum):
    SOFTWARE_CHANGE_PLANNING = "software_change_planning"
    ENTERPRISE_SUPPORT = "enterprise_support"
    INCIDENT_RESPONSE = "incident_response"
    TRANSACTION_EXECUTION = "transaction_execution"
    POLICY_EVALUATION = "policy_evaluation"
    AUTHORIZATION_DECISION = "authorization_decision"
    AUDIT = "audit"
    RESEARCH = "research"
    USER_ASSISTANCE = "user_assistance"
    NONE = "none"
