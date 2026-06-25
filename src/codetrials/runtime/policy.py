"""Synchronous pre-action Runtime policy engine."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.db.models import RuntimeSessionRecord
from codetrials.policy.dsl import (
    Decision,
    PolicyExpressionError,
    Rule,
    evaluate_rules,
    resolve_decision,
)
from codetrials.runtime.actions import RuntimeAction
from codetrials.runtime.intent import intent_from_session_json

RuntimeDecision = Literal["allow", "block", "stage", "rewrite", "require_approval", "defer"]


class RuntimePolicyRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    when: str
    decision: Decision
    reason_code: str | None = None
    explanation: str | None = None

    @field_validator("id", "when")
    @classmethod
    def value_is_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("runtime policy rule fields must not be blank")
        return value


class RuntimePolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rules: list[RuntimePolicyRule] = Field(default_factory=lambda: list[RuntimePolicyRule]())


@dataclass(frozen=True, slots=True)
class RuntimePolicyDecision:
    decision: RuntimeDecision
    reason_code: str
    matched_rules: tuple[str, ...]
    latency_ms: int


def load_runtime_policy(path: Path) -> RuntimePolicyConfig:
    document = cast("object", yaml.safe_load(path.read_text(encoding="utf-8")))
    if not isinstance(document, dict):
        raise ValueError("runtime policy must be a mapping")
    mapping = cast("dict[str, object]", document)
    section = mapping.get("runtime_policy", mapping)
    if not isinstance(section, dict):
        raise ValueError("runtime_policy must be a mapping")
    policy = RuntimePolicyConfig.model_validate(cast("dict[str, object]", section))
    validate_runtime_policy(policy)
    return policy


def validate_runtime_policy(policy: RuntimePolicyConfig) -> None:
    seen: set[str] = set()
    for rule in policy.rules:
        if rule.id in seen:
            raise ValueError(f"duplicate runtime policy rule id: {rule.id}")
        seen.add(rule.id)
        try:
            evaluate_rules((Rule(rule.id, rule.when, rule.decision),), _empty_context())
        except PolicyExpressionError as error:
            raise ValueError(f"invalid runtime policy rule {rule.id}: {error}") from error


def evaluate_runtime_policy(
    policy: RuntimePolicyConfig,
    *,
    action: RuntimeAction,
    session: RuntimeSessionRecord,
) -> RuntimePolicyDecision:
    started = time.monotonic()
    rules = tuple(Rule(rule.id, rule.when, rule.decision) for rule in policy.rules)
    matches = evaluate_rules(rules, runtime_policy_context(action, session))
    decision = _runtime_decision(resolve_decision(matches))
    latency_ms = round((time.monotonic() - started) * 1000)
    return RuntimePolicyDecision(
        decision=decision,
        reason_code=_reason_for(policy, matches[0].rule_id) if matches else "runtime.policy.none",
        matched_rules=tuple(match.rule_id for match in matches),
        latency_ms=latency_ms,
    )


def runtime_policy_context(
    action: RuntimeAction, session: RuntimeSessionRecord
) -> dict[str, object]:
    certificate = intent_from_session_json(session.normalized_intent_json)
    return {
        "action": {
            "type": action.action_type,
            "actor": action.actor,
            "target": action.target,
        },
        "file": {
            "path": action.payload.get("path") or action.target,
            "category": action.payload.get("category"),
        },
        "intent": {
            "domains": certificate.allowed_domains if certificate else [],
            "forbidden_domains": certificate.forbidden_domains if certificate else [],
            "task_type": certificate.task_type if certificate else None,
        },
        "session": {
            "agent_name": session.agent_name,
            "status": session.status,
        },
    }


def _empty_context() -> dict[str, object]:
    return {
        "action": {"type": "", "actor": "", "target": ""},
        "file": {"path": "", "category": ""},
        "intent": {"domains": [], "forbidden_domains": [], "task_type": None},
        "session": {"agent_name": "", "status": ""},
    }


def _reason_for(policy: RuntimePolicyConfig, rule_id: str) -> str:
    rule = next(rule for rule in policy.rules if rule.id == rule_id)
    return rule.reason_code or f"runtime.policy.{rule.id}"


def _runtime_decision(decision: Decision) -> RuntimeDecision:
    if decision == "warn":
        return "allow"
    return decision
