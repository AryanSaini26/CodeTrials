"""Signed source-free Conformance Records."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.twin.conformance.schema import ConformanceResult


class SignedConformanceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    artifact_type: str = "twin_conformance_record"
    record_id: str
    result: ConformanceResult
    envelope_hash: str
    evaluated_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_conformance_record(
    result: ConformanceResult,
    *,
    envelope_hash: str,
    evaluated_at: str,
    provider: SigningProvider | None = None,
) -> SignedConformanceRecord:
    signer = provider or FixtureProvider()
    identity = hash_obj({
        "result": result.model_dump(mode="json"),
        "envelope_hash": envelope_hash,
        "evaluated_at": evaluated_at,
    })
    unsigned = SignedConformanceRecord(
        record_id=f"conformance-{identity[:24]}",
        result=result,
        envelope_hash=envelope_hash,
        evaluated_at=evaluated_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def verify_conformance_record(
    record: SignedConformanceRecord,
    provider: SigningProvider,
) -> bool:
    return provider.verify(record.signed_payload(), record.signature)
