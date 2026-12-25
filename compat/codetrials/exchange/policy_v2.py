"""Relying-Party Policy v2 (v4.3, Trial 016).

The relying party (enterprise) makes its own admission decisions. A policy declares accepted
issuers, passport versions, algorithms, and action profiles; the resource categories it governs; the
evidence and maximum age; required authority and maximum delegation depth; the objective statuses it
tolerates; approval and refusal conditions; permit lifetime and single-use requirement; and its
revocation and fail-closed behavior. Compilation is deterministic, ambiguous rules fail validation,
the most restrictive applicable rule wins, and a policy can never grant authority a passport lacks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.action_profiles import ACTION_PROFILE_IDS

POLICY_V2_VERSION = "2.0"
_DECISIONS: frozenset[str] = frozenset({"admit", "approval_required", "refuse"})


@dataclass(frozen=True, slots=True)
class PolicyRuleV2:
    action_profile: str
    decision: str  # admit | approval_required | refuse
    resource_category: str = "*"
    max_delegation_depth: int = 4

    def matches(self, action_profile: str, resource_category: str) -> bool:
        prof_ok = self.action_profile in ("*", action_profile)
        res_ok = self.resource_category in ("*", resource_category)
        return prof_ok and res_ok


@dataclass(frozen=True, slots=True)
class RelyingPartyPolicyV2:
    policy_id: str
    audience: str
    accepted_issuers: tuple[str, ...] = ()
    accepted_passport_versions: tuple[str, ...] = ("2.0",)
    accepted_algorithms: tuple[str, ...] = ("ed25519",)
    rules: tuple[PolicyRuleV2, ...] = ()
    default_decision: str = "refuse"  # fail closed
    max_permit_lifetime_seconds: int = 120
    single_use_permits: bool = True
    require_proof_of_possession: bool = False
    fail_closed: bool = True
    limitations: tuple[str, ...] = field(default_factory=lambda: (
        "policy can never grant authority absent from the passport",
        "the most restrictive applicable rule wins; default is refuse",
    ))

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": POLICY_V2_VERSION,
            "policy_id": self.policy_id,
            "audience": self.audience,
            "accepted_issuers": list(self.accepted_issuers),
            "accepted_passport_versions": list(self.accepted_passport_versions),
            "accepted_algorithms": list(self.accepted_algorithms),
            "rules": [
                {"action_profile": r.action_profile, "decision": r.decision,
                 "resource_category": r.resource_category,
                 "max_delegation_depth": r.max_delegation_depth}
                for r in self.rules
            ],
            "default_decision": self.default_decision,
            "max_permit_lifetime_seconds": self.max_permit_lifetime_seconds,
            "single_use_permits": self.single_use_permits,
            "require_proof_of_possession": self.require_proof_of_possession,
            "fail_closed": self.fail_closed,
            "limitations": list(self.limitations),
            "label": "local_demo",
        }

    def policy_hash(self) -> str:
        from codetrials.exchange.common import hash_obj

        return hash_obj(self.to_public_dict())


@dataclass(frozen=True, slots=True)
class PolicyEvaluation:
    decision: str
    reason_codes: tuple[str, ...]
    matched: bool


def validate_policy(policy: RelyingPartyPolicyV2) -> tuple[bool, list[str]]:
    """Structurally validate a policy; ambiguous/unsafe policies are rejected (fail closed)."""
    errors: list[str] = []
    if policy.default_decision not in _DECISIONS:
        errors.append("invalid default_decision")
    if policy.default_decision == "admit":
        errors.append("default_decision must fail closed (not admit)")
    seen: dict[tuple[str, str], str] = {}
    for index, rule in enumerate(policy.rules):
        if rule.decision not in _DECISIONS:
            errors.append(f"rule[{index}] invalid decision")
        if rule.action_profile not in ("*", *ACTION_PROFILE_IDS):
            errors.append(f"rule[{index}] unknown action profile")
        key = (rule.action_profile, rule.resource_category)
        if key in seen and seen[key] != rule.decision:
            errors.append(f"rule[{index}] conflicts with an earlier rule for {key}")
        seen[key] = rule.decision
    if policy.max_permit_lifetime_seconds <= 0 or policy.max_permit_lifetime_seconds > 3600:
        errors.append("max_permit_lifetime_seconds must be in (0, 3600]")
    return (not errors, errors)


def evaluate_policy(
    policy: RelyingPartyPolicyV2, *, action_profile: str, resource_category: str,
    delegation_depth: int,
) -> PolicyEvaluation:
    """Evaluate the policy; the most restrictive matching rule wins, else the default."""
    ranked: list[tuple[int, str]] = []
    for rule in policy.rules:
        if not rule.matches(action_profile, resource_category):
            continue
        decision = rule.decision
        if delegation_depth > rule.max_delegation_depth:
            decision = "refuse"
        ranked.append((_rank(decision), decision))
    if not ranked:
        return PolicyEvaluation(
            policy.default_decision, (_reason(policy.default_decision),), matched=False)
    ranked.sort(reverse=True)  # most restrictive first
    decision = ranked[0][1]
    return PolicyEvaluation(decision, (_reason(decision),), matched=True)


_RANK: dict[str, int] = {"refuse": 2, "approval_required": 1, "admit": 0}


def _rank(decision: str) -> int:
    return _RANK.get(decision, 2)


def _reason(decision: str) -> str:
    return {
        "admit": "EXCHANGE_PASSPORT_VALID",
        "approval_required": "EXCHANGE_APPROVAL_REQUIRED",
        "refuse": "EXCHANGE_POLICY_DENY",
    }.get(decision, "EXCHANGE_POLICY_DENY")


def compile_policy(policy: RelyingPartyPolicyV2) -> dict[str, object]:
    """Deterministically compile a policy into a normalized, hashable plan."""
    ok, errors = validate_policy(policy)
    return {
        "schema_version": POLICY_V2_VERSION,
        "policy_id": policy.policy_id,
        "valid": ok,
        "errors": errors,
        "policy_hash": policy.policy_hash(),
        "rule_count": len(policy.rules),
        "default_decision": policy.default_decision,
    }


def default_policy_v2(audience: str, issuer_id: str) -> RelyingPartyPolicyV2:
    """A conservative starter relying-party policy for the developer-infrastructure wedge."""
    return RelyingPartyPolicyV2(
        policy_id="rp-v2-default",
        audience=audience,
        accepted_issuers=(issuer_id,),
        rules=(
            PolicyRuleV2("github_metadata_read", "admit", "repository"),
            PolicyRuleV2("github_pr_write", "admit", "repository"),
            PolicyRuleV2("github_workflow_change", "refuse", "*"),
            PolicyRuleV2("github_merge_gate", "approval_required", "repository"),
            PolicyRuleV2("mcp_read_only_tool", "admit", "*"),
            PolicyRuleV2("mcp_mutating_tool", "approval_required", "*"),
            PolicyRuleV2("mcp_sensitive_data_tool", "refuse", "*"),
        ),
    )


def parse_policy_v2(payload: object) -> RelyingPartyPolicyV2:
    """Parse a source-free policy dict into a RelyingPartyPolicyV2."""
    if not isinstance(payload, dict):
        return RelyingPartyPolicyV2(policy_id="invalid", audience="unknown")
    data = cast("dict[str, object]", payload)
    rules: list[PolicyRuleV2] = []
    raw_rules = data.get("rules")
    if isinstance(raw_rules, list):
        for entry in cast("list[object]", raw_rules):
            if isinstance(entry, dict):
                rule = cast("dict[str, object]", entry)
                depth = rule.get("max_delegation_depth", 4)
                rules.append(PolicyRuleV2(
                    action_profile=str(rule.get("action_profile", "*")),
                    decision=str(rule.get("decision", "refuse")),
                    resource_category=str(rule.get("resource_category", "*")),
                    max_delegation_depth=depth if isinstance(depth, int) else 4))
    return RelyingPartyPolicyV2(
        policy_id=str(data.get("policy_id", "unknown")),
        audience=str(data.get("audience", "unknown")),
        accepted_issuers=_str_tuple(data.get("accepted_issuers")),
        accepted_passport_versions=_str_tuple(data.get("accepted_passport_versions")) or ("2.0",),
        accepted_algorithms=_str_tuple(data.get("accepted_algorithms")) or ("ed25519",),
        rules=tuple(rules),
        default_decision=str(data.get("default_decision", "refuse")),
        max_permit_lifetime_seconds=_int(data.get("max_permit_lifetime_seconds"), 120),
        single_use_permits=bool(data.get("single_use_permits", True)),
        fail_closed=bool(data.get("fail_closed", True)),
    )


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return ()


def _int(value: object, default: int) -> int:
    if isinstance(value, bool):
        return default
    return value if isinstance(value, int) else default
