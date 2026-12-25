"""CloudEvents transaction-event export."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TransactionCloudEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    specversion: str = "1.0"
    id: str
    source: str = "urn:codetrials:transactions"
    type: str
    subject: str
    time: str
    datacontenttype: str = "application/json"
    data: dict[str, str | int | bool]


def transaction_cloudevent(
    *,
    event_id: str,
    event_type: str,
    transaction_id: str,
    timestamp: str,
    attributes: dict[str, str | int | bool],
) -> TransactionCloudEvent:
    return TransactionCloudEvent(
        id=event_id,
        type=f"dev.codetrials.transaction.{event_type}",
        subject=transaction_id,
        time=timestamp,
        data=attributes,
    )

