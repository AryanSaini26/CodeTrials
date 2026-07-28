"""Participant prepare, commit, and abort protocol contracts."""

from __future__ import annotations

from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj, make_id


class PrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    plan_hash: str
    step_id: str
    participant_id: str
    authority_hash: str
    resource_hash: str
    preconditions_hash: str
    reservation_hash: str
    idempotency_fingerprint: str
    requested_at: str


class PrepareResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_id: str
    participant_id: str
    status: Literal["prepared", "unsupported", "failed"]
    prepare_token: str = ""
    token_expires_at: str = ""
    evidence_hash: str
    reason_codes: list[str]


class CommitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    plan_hash: str
    step_id: str
    participant_id: str
    prepare_token: str
    idempotency_fingerprint: str
    permit_hash: str
    fencing_token: int = 0
    requested_at: str


class CommitResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_id: str
    participant_id: str
    status: Literal[
        "committed",
        "failed_before_effect",
        "failed_after_possible_effect",
        "outcome_unknown",
    ]
    effect_hash: str = ""
    evidence_hash: str
    reason_codes: list[str]


class AbortRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    plan_hash: str
    step_id: str
    participant_id: str
    prepare_token: str
    requested_at: str


class AbortResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_id: str
    participant_id: str
    status: Literal["aborted", "failed", "not_prepared"]
    evidence_hash: str
    reason_codes: list[str]


@runtime_checkable
class TransactionParticipant(Protocol):
    def prepare(self, request: PrepareRequest) -> PrepareResult: ...
    def commit(self, request: CommitRequest) -> CommitResult: ...
    def abort(self, request: AbortRequest) -> AbortResult: ...


class FixtureParticipant:
    """Deterministic participant used only by fixtures and controlled demos."""

    def __init__(
        self,
        participant_id: str,
        *,
        prepare_status: Literal["prepared", "unsupported", "failed"] = "prepared",
        commit_status: Literal[
            "committed",
            "failed_before_effect",
            "failed_after_possible_effect",
            "outcome_unknown",
        ] = "committed",
        token_expires_at: str = "2026-08-01T12:10:00Z",
    ) -> None:
        self.participant_id = participant_id
        self.prepare_status: Literal["prepared", "unsupported", "failed"] = prepare_status
        self.commit_status: Literal[
            "committed",
            "failed_before_effect",
            "failed_after_possible_effect",
            "outcome_unknown",
        ] = commit_status
        self.token_expires_at = token_expires_at

    def prepare(self, request: PrepareRequest) -> PrepareResult:
        token = (
            make_id("prepare-token", [request.model_dump(mode="json")])
            if self.prepare_status == "prepared"
            else ""
        )
        values = {
            "request": request.model_dump(mode="json"),
            "status": self.prepare_status,
            "prepare_token": token,
        }
        return PrepareResult(
            step_id=request.step_id,
            participant_id=self.participant_id,
            status=self.prepare_status,
            prepare_token=token,
            token_expires_at=self.token_expires_at if token else "",
            evidence_hash=hash_obj(values),
            reason_codes=[
                "TRANSACTION_STEP_PREPARED"
                if self.prepare_status == "prepared"
                else "TRANSACTION_PREPARE_FAILED"
            ],
        )

    def commit(self, request: CommitRequest) -> CommitResult:
        effect_hash = (
            hash_obj({"fingerprint": request.idempotency_fingerprint})
            if self.commit_status == "committed"
            else ""
        )
        return CommitResult(
            step_id=request.step_id,
            participant_id=self.participant_id,
            status=self.commit_status,
            effect_hash=effect_hash,
            evidence_hash=hash_obj({
                "request": request.model_dump(mode="json"),
                "status": self.commit_status,
                "effect_hash": effect_hash,
            }),
            reason_codes=[
                "TRANSACTION_STEP_COMMITTED"
                if self.commit_status == "committed"
                else (
                    "TRANSACTION_EFFECT_OUTCOME_UNKNOWN"
                    if self.commit_status in {
                        "failed_after_possible_effect",
                        "outcome_unknown",
                    }
                    else "TRANSACTION_COMMIT_FAILED"
                )
            ],
        )

    def abort(self, request: AbortRequest) -> AbortResult:
        return AbortResult(
            step_id=request.step_id,
            participant_id=self.participant_id,
            status="aborted",
            evidence_hash=hash_obj(request.model_dump(mode="json")),
            reason_codes=["TRANSACTION_STEP_ABORTED"],
        )
