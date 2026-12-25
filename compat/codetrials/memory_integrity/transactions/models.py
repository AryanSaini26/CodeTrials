"""Snapshot, read/write sets, CAS, guarantees, journal projection, and receipt."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.causal.vectors import VersionVector
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.signing import offline_provider
from codetrials.transactions.journal import DurableTransactionJournal, JournalEvent


class TransactionStatus(StrEnum):
    PROPOSED = "proposed"
    PRECONDITIONS_FAILED = "preconditions_failed"
    READY = "ready"
    COMMITTED = "committed"
    ABORTED = "aborted"
    PARTIAL = "partial"


class MemorySnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    snapshot_id: str
    captured_at: str
    version_vector: VersionVector
    memory_versions: tuple[tuple[str, str], ...]
    snapshot_hash: str


class CompareAndSet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    expected_version_hash: str
    proposed_write_hash: str


class TransactionPrecondition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    precondition_id: str
    category: str
    expected_hash: str
    observed_hash: str

    @property
    def satisfied(self) -> bool:
        return self.expected_hash == self.observed_hash


class BackendGuarantees(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend_category: str
    snapshot_reads: bool
    compare_and_set: bool
    atomic_ledger_and_index: bool
    guarantee: str
    limitations: tuple[str, ...]


class MemoryTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-transaction.v1"
    artifact_type: str = "memory_transaction"
    transaction_id: str
    snapshot: MemorySnapshot
    read_set: tuple[tuple[str, str], ...]
    write_set: tuple[str, ...]
    compare_and_set: tuple[CompareAndSet, ...]
    preconditions: tuple[TransactionPrecondition, ...]
    task_or_plan_hash: str
    journal_transaction_id: str
    guarantees: BackendGuarantees
    status: TransactionStatus
    reason_codes: tuple[str, ...]


class MemoryTransactionReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-transaction-receipt.v1"
    artifact_type: str = "memory_transaction_receipt"
    transaction_id: str
    transaction_hash: str
    status: TransactionStatus
    snapshot_hash: str
    read_set_hash: str
    write_set_hash: str
    journal_event_hashes: tuple[str, ...]
    guarantee: str
    limitations: tuple[str, ...]
    issued_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_snapshot(
    memories: tuple[MemoryObject, ...],
    *,
    captured_at: str,
    version_vector: VersionVector,
) -> MemorySnapshot:
    versions = tuple(sorted((memory.object_id, memory.digest()) for memory in memories))
    snapshot_hash = "sha256:" + hash_obj(
        {"captured_at": captured_at, "versions": versions, "vector": version_vector.entries}
    )
    return MemorySnapshot(
        snapshot_id="snapshot-" + snapshot_hash.removeprefix("sha256:")[:24],
        captured_at=captured_at,
        version_vector=version_vector,
        memory_versions=versions,
        snapshot_hash=snapshot_hash,
    )


def guarantees_for_backend(
    backend_category: str,
    *,
    snapshot_reads: bool,
    compare_and_set: bool,
    atomic_ledger_and_index: bool,
) -> BackendGuarantees:
    guarantee = (
        "atomic"
        if snapshot_reads and compare_and_set and atomic_ledger_and_index
        else "conditional"
        if snapshot_reads and compare_and_set
        else "best_effort"
    )
    limitations: list[str] = []
    if not snapshot_reads:
        limitations.append("snapshot_isolation_not_provided")
    if not compare_and_set:
        limitations.append("compare_and_set_not_provided")
    if not atomic_ledger_and_index:
        limitations.append("ledger_index_atomicity_not_provided")
    return BackendGuarantees(
        backend_category=backend_category,
        snapshot_reads=snapshot_reads,
        compare_and_set=compare_and_set,
        atomic_ledger_and_index=atomic_ledger_and_index,
        guarantee=guarantee,
        limitations=tuple(limitations),
    )


def evaluate_compare_and_set(condition: CompareAndSet, current_version_hash: str) -> bool:
    return condition.expected_version_hash == current_version_hash


def build_transaction(
    *,
    snapshot: MemorySnapshot,
    read_set: tuple[tuple[str, str], ...],
    write_set: tuple[str, ...],
    compare_and_set: tuple[CompareAndSet, ...],
    preconditions: tuple[TransactionPrecondition, ...],
    task_or_plan_hash: str,
    journal_transaction_id: str,
    guarantees: BackendGuarantees,
) -> MemoryTransaction:
    transaction_id = "memory-tx-" + hash_obj(
        {
            "snapshot": snapshot.snapshot_hash,
            "read_set": read_set,
            "write_set": write_set,
            "task_or_plan_hash": task_or_plan_hash,
        }
    )[:24]
    ready = all(item.satisfied for item in preconditions)
    return MemoryTransaction(
        transaction_id=transaction_id,
        snapshot=snapshot,
        read_set=tuple(sorted(read_set)),
        write_set=tuple(sorted(write_set)),
        compare_and_set=compare_and_set,
        preconditions=preconditions,
        task_or_plan_hash=task_or_plan_hash,
        journal_transaction_id=journal_transaction_id,
        guarantees=guarantees,
        status=TransactionStatus.READY if ready else TransactionStatus.PRECONDITIONS_FAILED,
        reason_codes=() if ready else ("MEMORY_TRANSACTION_ABORTED",),
    )


def record_in_transaction_journal(
    transaction: MemoryTransaction,
    *,
    journal_path: Path,
    occurred_at: str,
) -> tuple[JournalEvent, ...]:
    journal = DurableTransactionJournal(journal_path, transaction.journal_transaction_id)
    preconditions = journal.append(
        "preconditions_captured",
        occurred_at=occurred_at,
        plan_hash=transaction.task_or_plan_hash,
        payload={
            "memory_transaction_hash": hash_obj(transaction.model_dump(mode="json")),
            "snapshot_hash": transaction.snapshot.snapshot_hash,
            "precondition_count": len(transaction.preconditions),
        },
    )
    finalized = journal.append(
        "transaction_finalized",
        occurred_at=occurred_at,
        plan_hash=transaction.task_or_plan_hash,
        payload={
            "memory_transaction_id": transaction.transaction_id,
            "memory_status": transaction.status.value,
            "backend_guarantee": transaction.guarantees.guarantee,
        },
    )
    return preconditions, finalized


def build_transaction_receipt(
    *,
    transaction: MemoryTransaction,
    journal_events: tuple[JournalEvent, ...],
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemoryTransactionReceipt:
    signer = provider or FixtureProvider()
    unsigned = MemoryTransactionReceipt(
        transaction_id=transaction.transaction_id,
        transaction_hash="sha256:" + hash_obj(transaction.model_dump(mode="json")),
        status=transaction.status,
        snapshot_hash=transaction.snapshot.snapshot_hash,
        read_set_hash="sha256:" + hash_obj(transaction.read_set),
        write_set_hash="sha256:" + hash_obj(transaction.write_set),
        journal_event_hashes=tuple(event.event_hash for event in journal_events),
        guarantee=transaction.guarantees.guarantee,
        limitations=transaction.guarantees.limitations,
        issued_at=issued_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_transaction_receipt(
    receipt: MemoryTransactionReceipt,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(receipt.signer)
    return verifier is not None and verifier.verify(receipt.signed_payload(), receipt.signature)
