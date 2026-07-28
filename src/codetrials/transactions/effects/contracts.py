"""Content-addressed Side-Effect Contract construction."""

from __future__ import annotations

from codetrials.exchange.common import make_id
from codetrials.transactions.effects.schema import SideEffectContract
from codetrials.transactions.effects.validation import validate_effect_contract


def build_effect_contract(**values: object) -> SideEffectContract:
    seed = {key: value for key, value in values.items() if key != "contract_id"}
    contract = SideEffectContract.model_validate({
        **values,
        "contract_id": values.get("contract_id") or make_id("effect-contract", [seed]),
    })
    errors = validate_effect_contract(contract)
    if errors:
        raise ValueError("; ".join(errors))
    return contract
