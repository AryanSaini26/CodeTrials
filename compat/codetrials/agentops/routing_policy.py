"""AgentOps routing policy compiler.

Compiles a repo-specific, reusable routing policy from the trust model. Sensitive task categories
route to human ownership or strict guardrails; categories without enough local evidence route to
shadow-only. The policy is emitted as YAML and is fully public-safe (agent ids, category buckets,
and guardrail profile names only).
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.agentops.trust import AgentProfile, TrustModel

POLICY_VERSION = "1.0"

_HUMAN_REQUIRED: frozenset[str] = frozenset({"auth_change", "payment_change", "infra_change"})

_SENSITIVE_GUARDRAILS: dict[str, list[str]] = {
    "auth_change": ["appsec_validation_required", "release_assurance_required",
                    "codeowners_approval"],
    "payment_change": ["appsec_validation_required", "release_assurance_required",
                       "incident_sensitive"],
    "infra_change": ["pr_firewall", "release_assurance_required"],
    "ci_change": ["pr_firewall", "release_assurance_required"],
    "database_change": ["pr_firewall", "release_assurance_required"],
    "security_fix": ["appsec_validation_required"],
}

# Categories that route to an agent but under strict guardrails.
_STRICT_AGENT: frozenset[str] = frozenset({"ci_change", "database_change", "security_fix"})


class PolicyError(ValueError):
    pass


def _ranked_agents(model: TrustModel, category: str) -> list[AgentProfile]:
    rank = {"trust_high": 3, "trust_medium": 2, "trust_low": 1, "trust_insufficient_evidence": 0}
    conf_rank = {"high": 2, "medium": 1, "low": 0}
    candidates = [
        p for p in model.profiles_for(category)
        if p.trust_level != "trust_insufficient_evidence"
    ]
    candidates.sort(
        key=lambda p: (rank[p.trust_level], conf_rank.get(p.confidence, 0), p.sample_size),
        reverse=True,
    )
    return candidates


def compile_policy(model: TrustModel) -> dict[str, object]:
    """Compile a routing policy dict from a trust model."""
    categories = sorted({p.task_category for p in model.agent_profiles} | {"unknown"})
    task_routing: dict[str, object] = {}
    for category in categories:
        task_routing[category] = _entry_for(model, category)
    return {"version": POLICY_VERSION, "task_routing": task_routing}


def _entry_for(model: TrustModel, category: str) -> dict[str, object]:
    if category == "unknown":
        return {"decision": "shadow_only", "guardrails": ["pr_firewall"]}
    if category in _HUMAN_REQUIRED:
        return {
            "decision": "human_required",
            "guardrails": _SENSITIVE_GUARDRAILS.get(category, ["appsec_validation_required"]),
        }
    ranked = _ranked_agents(model, category)
    if not ranked:
        guardrails = _SENSITIVE_GUARDRAILS.get(category, ["pr_firewall"])
        return {"decision": "shadow_only", "guardrails": guardrails}
    preferred = ranked[0]
    fallback = ranked[1] if len(ranked) > 1 else ranked[0]
    if category in _STRICT_AGENT:
        guardrails = _SENSITIVE_GUARDRAILS.get(category, ["pr_firewall"])
    else:
        guardrails = [preferred.recommended_guardrail_profile]
    return {
        "preferred_agent": preferred.agent_id,
        "fallback_agent": fallback.agent_id,
        "max_attempts": 2,
        "guardrails": guardrails,
    }


def policy_to_yaml(policy: dict[str, object]) -> str:
    return yaml.safe_dump(policy, sort_keys=True, default_flow_style=False)


def load_policy(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    if not isinstance(raw, dict):
        raise PolicyError("policy must be a mapping")
    return cast("dict[str, object]", raw)


def validate_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(policy.get("version", "")) != POLICY_VERSION:
        errors.append(f"policy version must be {POLICY_VERSION}")
    routing = policy.get("task_routing")
    if not isinstance(routing, dict):
        errors.append("policy missing task_routing mapping")
        return errors
    for category, entry in cast("dict[str, object]", routing).items():
        if not isinstance(entry, dict):
            errors.append(f"{category}: entry must be a mapping")
            continue
        entry_map = cast("dict[str, object]", entry)
        has_decision = "decision" in entry_map
        has_agent = "preferred_agent" in entry_map
        if not has_decision and not has_agent:
            errors.append(f"{category}: entry needs a decision or a preferred_agent")
        if "guardrails" not in entry_map:
            errors.append(f"{category}: entry needs guardrails")
    return errors


def explain_policy(policy: dict[str, object]) -> str:
    routing = cast("dict[str, object]", policy.get("task_routing", {}))
    lines = [f"Routing policy v{policy.get('version')} with {len(routing)} categories:"]
    for category, entry in sorted(routing.items()):
        entry_map = cast("dict[str, object]", entry)
        if "decision" in entry_map:
            guardrails = ", ".join(cast("list[str]", entry_map.get("guardrails", [])))
            lines.append(f"- {category}: {entry_map['decision']} (guardrails: {guardrails})")
        else:
            lines.append(
                f"- {category}: prefer {entry_map.get('preferred_agent')} "
                f"(fallback {entry_map.get('fallback_agent')})"
            )
    return "\n".join(lines)
