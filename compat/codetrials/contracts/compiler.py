"""Deterministic contract compiler (Trial 010) and versioning (Trials 011-012).

Compiles a validated contract into a deterministic, hashable evaluation plan: each objective becomes
a compiled step binding it to an existing adapter/evaluator, its required artifacts, freshness, and
failure behavior. Same contract → same compiled plan. Also provides source-free versioning, diff,
and approval records.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import find_forbidden_keys, hash_obj
from codetrials.contracts.objectives import definition_for, is_supported
from codetrials.contracts.reasons import APPROVAL_CATEGORIES

SCHEMA_VERSION = "1.0"


def _objectives(contract: object) -> list[dict[str, object]]:
    if isinstance(contract, dict):
        items = cast("dict[str, object]", contract).get("objectives", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", o) for o in cast("list[object]", items)
                    if isinstance(o, dict)]
    return []


def compile_contract(contract: object, *, label: str = "local_demo") -> dict[str, object]:
    """Compile a contract into a deterministic evaluation plan."""
    data: dict[str, object] = cast("dict[str, object]", contract) if isinstance(
        contract, dict) else {}
    steps: list[dict[str, object]] = []
    unsupported: list[str] = []
    for objective in _objectives(data):
        evaluation = str(objective.get("evaluation", ""))
        definition = definition_for(evaluation)
        supported = is_supported(evaluation)
        if not supported:
            unsupported.append(str(objective.get("id", evaluation)))
        steps.append({
            "objective_id": str(objective.get("id", "unknown")),
            "category": str(objective.get("category", "unknown")),
            "adapter": definition.adapter if definition else str(
                objective.get("evidence_source", "unknown")),
            "evaluator": evaluation,
            "required_artifacts": list(definition.required_artifacts) if definition else [],
            "freshness_days": int(str(objective.get("evidence_max_age_days", 7)) or 7),
            "failure_behavior": "insufficient_evidence",
            "remediation_window_days": int(str(objective.get("remediation_window_days", 7)) or 7),
            "target": str(objective.get("target", "met")),
            "supported": supported,
        })
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "contract_id": str(data.get("contract_id", "unknown")),
        "profile": str(data.get("profile", "unknown")),
        "step_count": len(steps),
        "unsupported_objectives": unsupported,
        "steps": steps,
        "reason_codes": ["CONTRACT_COMPILED"],
        "limitations": [
            "compiled_plan_is_deterministic_and_source_free",
            "unsupported_objectives_are_labelled_not_silently_dropped",
        ],
    }
    plan["compiled_plan_hash"] = hash_obj({k: v for k, v in plan.items()
                                           if k != "compiled_plan_hash"})
    if find_forbidden_keys(plan):
        plan["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return plan


def contract_version_hash(contract: object) -> str:
    data = cast("dict[str, object]", contract) if isinstance(contract, dict) else {}
    return hash_obj({k: v for k, v in data.items() if k != "contract_id"})


def diff_contracts(old: object, new: object) -> dict[str, object]:
    """Return a source-free diff between two contract versions (objective/scope changes)."""
    old_obj = {str(o.get("id")): o for o in _objectives(old)}
    new_obj = {str(o.get("id")): o for o in _objectives(new)}
    added = sorted(set(new_obj) - set(old_obj))
    removed = sorted(set(old_obj) - set(new_obj))
    changed = sorted(
        oid for oid in set(old_obj) & set(new_obj)
        if hash_obj(old_obj[oid]) != hash_obj(new_obj[oid]))
    scope_changed = _scope(old) != _scope(new)
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "added_objectives": added,
        "removed_objectives": removed,
        "changed_objectives": changed,
        "scope_changed": scope_changed,
        "old_version_hash": contract_version_hash(old),
        "new_version_hash": contract_version_hash(new),
        "reason_codes": (
            ["CONTRACT_SCOPE_CHANGED"] if (added or removed or scope_changed)
            else ["CONTRACT_COMPILED"]),
    }


def _scope(contract: object) -> dict[str, object]:
    if isinstance(contract, dict):
        scope = cast("dict[str, object]", contract).get("scope", {})
        if isinstance(scope, dict):
            return cast("dict[str, object]", scope)
    return {}


def approval_record(
    contract: object, *, category: str = "draft", label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free approval record for a contract (no personal identities)."""
    category = category if category in APPROVAL_CATEGORIES else "draft"
    record: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "contract_version_hash": contract_version_hash(contract),
        "approval_category": category,
        "approved_at_bucket": "recorded",
        "reason_codes": ["CONTRACT_COMPILED"],
        "limitations": ["approval_records_a_category_not_a_personal_identity"],
    }
    record["approval_hash"] = hash_obj({k: v for k, v in record.items() if k != "approval_hash"})
    return record


def explain_contract(contract: object) -> str:
    data: dict[str, object] = cast("dict[str, object]", contract) if isinstance(
        contract, dict) else {}
    objectives = _objectives(data)
    supported = sum(1 for o in objectives if is_supported(str(o.get("evaluation", ""))))
    return (
        f"Contract [{data.get('profile', 'unknown')}]: {len(objectives)} objectives "
        f"({supported} supported by existing evidence adapters), "
        f"contract {str(data.get('contract_id', 'unknown'))[:12]}. "
        "Source-free: categories, buckets, and hashes only; composes existing evidence, no new "
        "detector."
    )
