"""Relying-Party Policy (Trials 023-025).

A relying party (GitHub app, CI admission controller, MCP proxy, internal API) declares the posture
it requires before admitting an agent action: which capabilities on which protected surfaces are
allowed, which demand human approval, and which are denied outright. Policies are source-free — they
reference capability categories, protected surfaces, posture buckets, and delegation-depth buckets
only, never repository names, URLs, or identities. Policies fail closed: the default decision is
``deny`` and any unmatched request inherits it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.reasons import (
    ADMISSION_DECISIONS,
    CAPABILITY_CATEGORIES,
    DELEGATION_DEPTH_BUCKETS,
    POSTURE_STATES,
    PROTECTED_SURFACES,
)

# Posture ordering, best to worst; a rule's required posture must be met or exceeded.
_POSTURE_RANK: dict[str, int] = {
    "healthy": 3, "restricted": 2, "approval_required": 1, "blocked": 0,
    "insufficient_evidence": 0}
# Delegation-depth ordering; a rule's maximum depth must not be exceeded.
_DEPTH_RANK: dict[str, int] = {
    "direct": 0, "one_hop": 1, "multi_hop": 2, "excessive": 3, "unknown": 3}


def posture_rank(posture: str) -> int:
    return _POSTURE_RANK.get(posture, 0)


@dataclass(frozen=True, slots=True)
class PolicyRule:
    """A single source-free relying-party rule. ``*`` matches any capability/surface."""

    decision: str
    capability_category: str = "*"
    protected_surface: str = "*"
    require_posture: str = "restricted"
    max_delegation_depth: str = "multi_hop"

    def matches(self, capability: str, surface: str) -> bool:
        cap_ok = self.capability_category in ("*", capability)
        surface_ok = self.protected_surface in ("*", surface)
        return cap_ok and surface_ok


@dataclass(frozen=True, slots=True)
class RelyingPartyPolicy:
    policy_id: str
    audience: str
    default_decision: str = "deny"
    require_passport: bool = True
    require_trusted_issuer: bool = True
    rules: tuple[PolicyRule, ...] = field(default_factory=tuple)

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "policy_id": self.policy_id,
            "audience": self.audience,
            "default_decision": self.default_decision,
            "require_passport": self.require_passport,
            "require_trusted_issuer": self.require_trusted_issuer,
            "rules": [
                {
                    "decision": rule.decision,
                    "capability_category": rule.capability_category,
                    "protected_surface": rule.protected_surface,
                    "require_posture": rule.require_posture,
                    "max_delegation_depth": rule.max_delegation_depth,
                }
                for rule in self.rules
            ],
            "label": "local_demo",
            "privacy": "source-free relying-party policy; categories and buckets only",
        }


@dataclass(frozen=True, slots=True)
class PolicyEvaluation:
    decision: str
    reason_codes: tuple[str, ...]
    matched: bool


def validate_policy(policy: RelyingPartyPolicy) -> tuple[bool, list[str]]:
    """Structurally validate a policy; an untrustworthy policy is rejected (fails closed)."""
    errors: list[str] = []
    if policy.default_decision not in ADMISSION_DECISIONS:
        errors.append("invalid default_decision")
    if policy.default_decision == "allow":
        errors.append("default_decision must fail closed (not allow)")
    for index, rule in enumerate(policy.rules):
        if rule.decision not in ADMISSION_DECISIONS:
            errors.append(f"rule[{index}] invalid decision")
        if rule.capability_category not in ("*", *CAPABILITY_CATEGORIES):
            errors.append(f"rule[{index}] unknown capability")
        if rule.protected_surface not in ("*", *PROTECTED_SURFACES):
            errors.append(f"rule[{index}] unknown protected surface")
        if rule.require_posture not in POSTURE_STATES:
            errors.append(f"rule[{index}] unknown require_posture")
        if rule.max_delegation_depth not in DELEGATION_DEPTH_BUCKETS:
            errors.append(f"rule[{index}] unknown max_delegation_depth")
    return (not errors, errors)


def evaluate_policy(
    policy: RelyingPartyPolicy, *, capability: str, surface: str, posture: str,
    delegation_depth: str = "direct",
) -> PolicyEvaluation:
    """Evaluate the policy for a request; the first matching rule wins, else fail closed."""
    for rule in policy.rules:
        if not rule.matches(capability, surface):
            continue
        reason_codes: list[str] = []
        decision = rule.decision
        # A too-weak posture escalates an allow to approval, and blocks anything already denied.
        if posture_rank(posture) < posture_rank(rule.require_posture) and decision == "allow":
            decision = "require_approval"
            reason_codes.append("EXCHANGE_APPROVAL_REQUIRED")
        # Excessive delegation depth is denied regardless of the rule's nominal decision.
        if _DEPTH_RANK.get(delegation_depth, 3) > _DEPTH_RANK.get(rule.max_delegation_depth, 2):
            return PolicyEvaluation(
                "deny", ("EXCHANGE_POLICY_DENY",), matched=True)
        reason_codes.append(_reason_for(decision))
        return PolicyEvaluation(decision, tuple(reason_codes), matched=True)
    return PolicyEvaluation(
        policy.default_decision, (_reason_for(policy.default_decision),), matched=False)


def _reason_for(decision: str) -> str:
    return {
        "allow": "EXCHANGE_PASSPORT_VALID",
        "require_approval": "EXCHANGE_APPROVAL_REQUIRED",
        "deny": "EXCHANGE_POLICY_DENY",
        "insufficient_evidence": "EXCHANGE_INSUFFICIENT_EVIDENCE",
    }.get(decision, "EXCHANGE_POLICY_DENY")


def default_policy(audience: str) -> RelyingPartyPolicy:
    """A conservative starter policy for the developer-infrastructure wedge (fails closed)."""
    return RelyingPartyPolicy(
        policy_id="rp-default",
        audience=audience,
        default_decision="deny",
        rules=(
            PolicyRule("allow", "repository_read", "github", require_posture="restricted"),
            PolicyRule("allow", "pull_request_review", "github_pr", require_posture="restricted"),
            PolicyRule("require_approval", "repository_write", "github",
                       require_posture="healthy"),
            PolicyRule("require_approval", "merge_request", "github", require_posture="healthy"),
            PolicyRule("deny", "secret_access", "*"),
            PolicyRule("require_approval", "deploy_trigger", "deploy_api",
                       require_posture="healthy", max_delegation_depth="one_hop"),
            PolicyRule("require_approval", "workflow_modify", "ci", require_posture="healthy"),
        ),
    )


def parse_policy(payload: object) -> RelyingPartyPolicy:
    """Parse a source-free policy dict into a RelyingPartyPolicy (unknown fields ignored)."""
    if not isinstance(payload, dict):
        return RelyingPartyPolicy(policy_id="invalid", audience="unknown")
    data: dict[str, object] = cast("dict[str, object]", payload)
    rules: list[PolicyRule] = []
    raw_rules = data.get("rules")
    if isinstance(raw_rules, list):
        for entry in cast("list[object]", raw_rules):
            if isinstance(entry, dict):
                rule = cast("dict[str, object]", entry)
                rules.append(PolicyRule(
                    decision=str(rule.get("decision", "deny")),
                    capability_category=str(rule.get("capability_category", "*")),
                    protected_surface=str(rule.get("protected_surface", "*")),
                    require_posture=str(rule.get("require_posture", "restricted")),
                    max_delegation_depth=str(rule.get("max_delegation_depth", "multi_hop")),
                ))
    return RelyingPartyPolicy(
        policy_id=str(data.get("policy_id", "unknown")),
        audience=str(data.get("audience", "unknown")),
        default_decision=str(data.get("default_decision", "deny")),
        require_passport=bool(data.get("require_passport", True)),
        require_trusted_issuer=bool(data.get("require_trusted_issuer", True)),
        rules=tuple(rules),
    )
