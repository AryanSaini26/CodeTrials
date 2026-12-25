"""Deterministic serialization helpers for Twin IR."""

from __future__ import annotations

import json

from codetrials.twin.ir.schema import OperationalTwinIR


def serialize_ir(model: OperationalTwinIR) -> str:
    return json.dumps(model.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def parse_ir(text: str) -> OperationalTwinIR:
    return OperationalTwinIR.model_validate_json(text)
