"""History-preserving model-abstraction refinement records."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RefinementRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    before_model_hash: str
    after_model_hash: str
    triggering_counterexample_hash: str
    refinement_category: str
    preserved_history_hashes: tuple[str, ...]
    review_status: Literal["review_required"] = "review_required"
    refinement_hash: str


def create_refinement(
    *,
    before_model_hash: str,
    after_model_hash: str,
    counterexample_hash: str,
    category: str,
    history_hashes: tuple[str, ...],
) -> RefinementRecord:
    if before_model_hash == after_model_hash:
        raise ValueError("refinement must create a new model version")
    preserved = tuple(sorted(set(history_hashes) | {before_model_hash}))
    seed = {
        "before_model_hash": before_model_hash,
        "after_model_hash": after_model_hash,
        "triggering_counterexample_hash": counterexample_hash,
        "refinement_category": category,
        "preserved_history_hashes": preserved,
    }
    refinement_hash = hashlib.sha256(
        json.dumps(seed, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()
    return RefinementRecord(
        before_model_hash=before_model_hash,
        after_model_hash=after_model_hash,
        triggering_counterexample_hash=counterexample_hash,
        refinement_category=category,
        preserved_history_hashes=preserved,
        refinement_hash=refinement_hash,
    )
