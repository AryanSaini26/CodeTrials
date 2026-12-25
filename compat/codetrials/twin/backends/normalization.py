"""Cross-backend result normalization and disagreement detection."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.backends.base import BackendResult


class BackendComparison(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    agreement: bool
    review_required: bool
    statuses: tuple[tuple[str, str], ...]
    reason_codes: tuple[str, ...]


def compare_backend_results(results: tuple[BackendResult, ...]) -> BackendComparison:
    statuses = tuple(
        sorted((item.backend, item.verification_status.value) for item in results)
    )
    unique = {status for _, status in statuses}
    disagreement = len(unique) > 1
    return BackendComparison(
        agreement=not disagreement,
        review_required=disagreement,
        statuses=statuses,
        reason_codes=("TWIN_BACKEND_DISAGREEMENT",) if disagreement else (),
    )
