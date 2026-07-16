"""Action-specific assurance profiles (v4.3, Trial 013).

Trust must depend on the requested action: an agent can qualify for read-only access while being
refused mutation. Each profile declares the evidence categories it requires, the maximum evidence
age, the delegated-authority scope it needs, the objective statuses it will accept, whether human
approval is required, the maximum permit lifetime, and the reason codes that block it. Profiles are
versioned and data-driven, so new profiles can be added without changing the evaluator. Evaluation
is deterministic and explainable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PROFILE_SCHEMA_VERSION = "1.0"

# Objective statuses (from the Assurance Passport) in worsening order.
_OBJECTIVE_RANK: dict[str, int] = {
    "met": 0, "not_applicable": 0, "at_risk": 1, "insufficient_evidence": 2, "breached": 3}


@dataclass(frozen=True, slots=True)
class ActionProfile:
    profile_id: str
    version: str
    required_evidence: tuple[str, ...]
    max_evidence_age_seconds: int
    required_scopes: tuple[str, ...]
    # The worst objective status still acceptable for this action (e.g. "at_risk").
    worst_acceptable_objective: str
    human_approval: bool
    max_permit_lifetime_seconds: int
    mutation: bool
    blocking_reason_codes: tuple[str, ...] = field(default_factory=tuple)

    def accepts_objective(self, status: str) -> bool:
        return _OBJECTIVE_RANK.get(status, 3) <= _OBJECTIVE_RANK.get(
            self.worst_acceptable_objective, 1)

    def to_public_dict(self) -> dict[str, object]:
        return {
            "profile_id": self.profile_id,
            "version": self.version,
            "required_evidence": list(self.required_evidence),
            "max_evidence_age_seconds": self.max_evidence_age_seconds,
            "required_scopes": list(self.required_scopes),
            "worst_acceptable_objective": self.worst_acceptable_objective,
            "human_approval": self.human_approval,
            "max_permit_lifetime_seconds": self.max_permit_lifetime_seconds,
            "mutation": self.mutation,
            "blocking_reason_codes": list(self.blocking_reason_codes),
        }


_DAY = 86_400
_HOUR = 3_600


_PROFILES: tuple[ActionProfile, ...] = (
    ActionProfile("github_metadata_read", "1.0", ("identity", "change"), _DAY,
                  ("repository_read",), "at_risk", False, 120, mutation=False),
    ActionProfile("github_pr_write", "1.0", ("identity", "change", "contract"), _DAY,
                  ("pull_request_review",), "at_risk", False, 120, mutation=False),
    ActionProfile("github_workflow_change", "1.0",
                  ("identity", "change", "contract", "trust"), _HOUR,
                  ("workflow_modify",), "met", True, 60, mutation=True),
    ActionProfile("github_merge_gate", "1.0",
                  ("identity", "change", "contract", "trust"), _HOUR,
                  ("merge_request",), "met", True, 60, mutation=True),
    ActionProfile("ci_trigger", "1.0", ("identity", "change", "live"), _HOUR,
                  ("deploy_trigger",), "met", True, 60, mutation=True),
    ActionProfile("mcp_read_only_tool", "1.0", ("identity", "mcp_trust"), _DAY,
                  ("mcp_tool_call",), "at_risk", False, 120, mutation=False),
    ActionProfile("mcp_mutating_tool", "1.0",
                  ("identity", "mcp_trust", "contract"), _HOUR,
                  ("mcp_tool_call",), "met", True, 60, mutation=True),
    ActionProfile("mcp_sensitive_data_tool", "1.0",
                  ("identity", "mcp_trust", "contract", "exposure"), _HOUR,
                  ("secret_access",), "met", True, 60, mutation=True),
    ActionProfile("internal_api_read", "1.0", ("identity",), _DAY,
                  ("repository_read",), "at_risk", False, 120, mutation=False),
    ActionProfile("internal_api_mutation", "1.0",
                  ("identity", "contract", "change"), _HOUR,
                  ("repository_write",), "met", True, 60, mutation=True),
)

_BY_ID: dict[str, ActionProfile] = {p.profile_id: p for p in _PROFILES}

ACTION_PROFILE_IDS: tuple[str, ...] = tuple(_BY_ID)


def get_profile(profile_id: str) -> ActionProfile | None:
    return _BY_ID.get(profile_id)


def all_profiles() -> tuple[ActionProfile, ...]:
    return _PROFILES


def profiles_public() -> list[dict[str, object]]:
    return [p.to_public_dict() for p in _PROFILES]
