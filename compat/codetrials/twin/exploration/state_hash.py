"""Deterministic state hashing."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

type StateScalar = bool | int | str
type StateValue = StateScalar | tuple[StateScalar, ...]
type ExplorerState = dict[str, StateValue]


def canonical_state_bytes(state: Mapping[str, StateValue]) -> bytes:
    return json.dumps(state, separators=(",", ":"), sort_keys=True).encode()


def state_hash(state: Mapping[str, StateValue]) -> str:
    return hashlib.sha256(canonical_state_bytes(state)).hexdigest()
