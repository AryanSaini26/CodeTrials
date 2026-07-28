"""Side-Effect Contract consistency checks."""

from __future__ import annotations

from codetrials.transactions.effects.schema import SideEffectContract


def validate_effect_contract(contract: SideEffectContract) -> tuple[str, ...]:
    errors: list[str] = []
    if contract.irreversible != (contract.effect_class == "irreversible"):
        errors.append("irreversibility flag and effect class disagree")
    if contract.irreversible and contract.compensation_support:
        errors.append("irreversible effects cannot claim automatic compensation")
    if contract.irreversible and not contract.required_approval:
        errors.append("irreversible effects require approval")
    if contract.prepare_support and not contract.commit_support:
        errors.append("prepare support requires commit support")
    if contract.abort_support and not contract.prepare_support:
        errors.append("abort support requires prepare support")
    if contract.effect_class in {"compensable", "reversible"} and not (
        contract.compensation_support
    ):
        errors.append("compensable effect class requires compensation support")
    if contract.effect_class == "read_only" and contract.commit_support:
        errors.append("read-only effects do not commit")
    return tuple(errors)
