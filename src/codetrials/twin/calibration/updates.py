"""Review-gated model updates with property-weakening prevention."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class ModelUpdateProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    proposal_id: str
    current_model_hash: str
    proposed_model_hash: str
    current_property_hashes: tuple[str, ...]
    proposed_property_hashes: tuple[str, ...]
    added_property_hashes: tuple[str, ...]
    removed_property_hashes: tuple[str, ...]
    calibration_hash: str
    status: str
    reason_codes: tuple[str, ...]


class ApprovedModelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    proposal_id: str
    current_model_hash: str
    proposed_model_hash: str
    approved_by_category: str
    approved_at: str
    approval_hash: str


def propose_model_update(
    *,
    current_model_hash: str,
    proposed_model_hash: str,
    current_property_hashes: tuple[str, ...],
    proposed_property_hashes: tuple[str, ...],
    calibration_hash: str,
) -> ModelUpdateProposal:
    current = set(current_property_hashes)
    proposed = set(proposed_property_hashes)
    removed = tuple(sorted(current - proposed))
    added = tuple(sorted(proposed - current))
    identity = {
        "current_model_hash": current_model_hash,
        "proposed_model_hash": proposed_model_hash,
        "calibration_hash": calibration_hash,
        "current_properties": sorted(current),
        "proposed_properties": sorted(proposed),
    }
    return ModelUpdateProposal(
        proposal_id=f"model-update-{hash_obj(identity)[:24]}",
        current_model_hash=current_model_hash,
        proposed_model_hash=proposed_model_hash,
        current_property_hashes=tuple(sorted(current)),
        proposed_property_hashes=tuple(sorted(proposed)),
        added_property_hashes=added,
        removed_property_hashes=removed,
        calibration_hash=calibration_hash,
        status="blocked_property_weakening" if removed else "review_required",
        reason_codes=(
            ("TWIN_PROPERTY_WEAKENING_BLOCKED",)
            if removed
            else ("TWIN_MODEL_UPDATE_REVIEW_REQUIRED",)
        ),
    )


def approve_model_update(
    proposal: ModelUpdateProposal,
    *,
    approved_by_category: str,
    approved_at: str,
    confirm: bool,
) -> ApprovedModelUpdate:
    if not confirm:
        raise ValueError("model update approval requires explicit confirmation")
    if proposal.removed_property_hashes:
        raise ValueError("automatic property weakening is prohibited")
    if proposal.status != "review_required":
        raise ValueError("model update proposal is not reviewable")
    payload = {
        "proposal_id": proposal.proposal_id,
        "current_model_hash": proposal.current_model_hash,
        "proposed_model_hash": proposal.proposed_model_hash,
        "approved_by_category": approved_by_category,
        "approved_at": approved_at,
    }
    return ApprovedModelUpdate(**payload, approval_hash=hash_obj(payload))
