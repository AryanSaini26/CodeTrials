"""Honest, provider-neutral memory backend adapters.

The adapters normalize lifecycle evidence and fixture semantics; they do not claim live vendor
certification. Provider SDK calls remain delegated to deployments and their pinned versions.
"""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class BackendStatus(StrEnum):
    NATIVE = "native"
    TRANSACTION_VERIFIED = "transaction_verified"
    FIXTURE_VALIDATED = "fixture_validated"
    DELEGATED_VERIFICATION = "delegated_verification"
    IMPORT_ONLY = "import_only"
    EXPERIMENTAL = "experimental"
    UNSUPPORTED = "unsupported"


class BackendCapability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    read: bool = True
    write: bool = True
    compare_and_set: bool = False
    delete: bool = True
    search: bool = True
    snapshot: bool = True
    export: bool = True
    verify_write: bool = True
    verify_delete: bool = True


class MemoryBackendRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    content_hash: str
    scope_hash: str
    metadata_hash: str
    version: int = 1
    record_category: str = "generated_memory"


class BackendSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    snapshot_id: str
    backend_name: str
    captured_at: str
    versions: tuple[tuple[str, int, str], ...]


class BackendCompatibility(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend_name: str
    provider: str
    status: BackendStatus
    capabilities: BackendCapability
    semantics: tuple[str, ...]
    limitations: tuple[str, ...]
    documentation_reference: str


@runtime_checkable
class MemoryBackendAdapter(Protocol):
    def detect_backend(self) -> BackendCompatibility: ...

    def read(self, memory_id: str) -> MemoryBackendRecord | None: ...

    def write(self, record: MemoryBackendRecord) -> bool: ...

    def compare_and_set(
        self, memory_id: str, expected_version: int, replacement: MemoryBackendRecord
    ) -> bool: ...

    def delete(self, memory_id: str) -> bool: ...

    def search(self, *, scope_hash: str) -> tuple[MemoryBackendRecord, ...]: ...

    def snapshot(self, *, captured_at: str) -> BackendSnapshot: ...

    def export(self) -> tuple[MemoryBackendRecord, ...]: ...

    def verify_write(self, record: MemoryBackendRecord) -> bool: ...

    def verify_delete(self, memory_id: str) -> bool: ...

    def report_limitations(self) -> tuple[str, ...]: ...


class FixtureMemoryAdapter:
    """Deterministic metadata-only implementation shared by provider fixture adapters."""

    def __init__(self, compatibility: BackendCompatibility) -> None:
        self.compatibility = compatibility
        self._records: dict[str, MemoryBackendRecord] = {}

    def detect_backend(self) -> BackendCompatibility:
        return self.compatibility

    def read(self, memory_id: str) -> MemoryBackendRecord | None:
        return self._records.get(memory_id)

    def write(self, record: MemoryBackendRecord) -> bool:
        if not self.compatibility.capabilities.write:
            return False
        self._records[record.memory_id] = record
        return True

    def compare_and_set(
        self, memory_id: str, expected_version: int, replacement: MemoryBackendRecord
    ) -> bool:
        if not self.compatibility.capabilities.compare_and_set:
            return False
        current = self._records.get(memory_id)
        if current is None or current.version != expected_version:
            return False
        if replacement.memory_id != memory_id or replacement.version <= expected_version:
            return False
        self._records[memory_id] = replacement
        return True

    def delete(self, memory_id: str) -> bool:
        if not self.compatibility.capabilities.delete:
            return False
        existed = memory_id in self._records
        self._records.pop(memory_id, None)
        return existed

    def search(self, *, scope_hash: str) -> tuple[MemoryBackendRecord, ...]:
        if not self.compatibility.capabilities.search:
            return ()
        return tuple(
            sorted(
                (record for record in self._records.values() if record.scope_hash == scope_hash),
                key=lambda record: record.memory_id,
            )
        )

    def snapshot(self, *, captured_at: str) -> BackendSnapshot:
        versions = tuple(
            sorted(
                (record.memory_id, record.version, record.content_hash)
                for record in self._records.values()
            )
        )
        return BackendSnapshot(
            snapshot_id="backend-snapshot-"
            + hash_obj((self.compatibility.backend_name, versions))[:24],
            backend_name=self.compatibility.backend_name,
            captured_at=captured_at,
            versions=versions,
        )

    def export(self) -> tuple[MemoryBackendRecord, ...]:
        return tuple(sorted(self._records.values(), key=lambda record: record.memory_id))

    def verify_write(self, record: MemoryBackendRecord) -> bool:
        return self._records.get(record.memory_id) == record

    def verify_delete(self, memory_id: str) -> bool:
        return memory_id not in self._records

    def report_limitations(self) -> tuple[str, ...]:
        return self.compatibility.limitations


class OpenAISandboxMemoryAdapter(FixtureMemoryAdapter):
    """Experimental projection with hard separation of history and generated memory namespaces."""

    def __init__(self) -> None:
        super().__init__(_compatibility("openai_sandbox_memory"))
        self._conversation_history: dict[str, MemoryBackendRecord] = {}

    def write(self, record: MemoryBackendRecord) -> bool:
        if record.record_category == "conversation_history":
            self._conversation_history[record.memory_id] = record
            return True
        if record.record_category != "generated_memory":
            return False
        return super().write(record)

    def read_history(self, memory_id: str) -> MemoryBackendRecord | None:
        return self._conversation_history.get(memory_id)

    def export(self) -> tuple[MemoryBackendRecord, ...]:
        """Only generated-memory artifacts cross the adapter export boundary."""
        return super().export()


class FilesystemMarkdownAdapter(FixtureMemoryAdapter):
    """Contained metadata-only Markdown adapter for coding-agent memory."""

    def __init__(self, root: Path) -> None:
        super().__init__(_compatibility("filesystem_markdown"))
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, memory_id: str) -> Path:
        if not memory_id.replace("-", "").replace("_", "").isalnum():
            raise ValueError("unsafe memory id")
        path = (self.root / f"{memory_id}.md").resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("memory path escapes adapter root")
        return path

    def write(self, record: MemoryBackendRecord) -> bool:
        if not super().write(record):
            return False
        payload = record.model_dump(mode="json")
        self._path(record.memory_id).write_text(
            "---\n" + json.dumps(payload, sort_keys=True) + "\n---\n",
            encoding="utf-8",
        )
        return True

    def delete(self, memory_id: str) -> bool:
        existed = super().delete(memory_id)
        path = self._path(memory_id)
        if path.exists() and not path.is_symlink():
            path.unlink()
        return existed

    def verify_write(self, record: MemoryBackendRecord) -> bool:
        return super().verify_write(record) and self._path(record.memory_id).is_file()

    def verify_delete(self, memory_id: str) -> bool:
        return super().verify_delete(memory_id) and not self._path(memory_id).exists()


class IetfMemoryCell(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "draft-saihm-memory-protocol-00-projection"
    cell_id: str
    holder_id_hash: str
    content_hash: str
    scope_hash: str
    recorded_at: str
    experimental: bool = True
    limitations: tuple[str, ...] = (
        "experimental individual Internet-Draft projection; not an IETF standard",
        "encryption, wallet binding, chain anchoring, and erasure are not implemented",
    )


def export_ietf_cell(
    record: MemoryBackendRecord, *, holder_id_hash: str, recorded_at: str
) -> IetfMemoryCell:
    return IetfMemoryCell(
        cell_id=record.memory_id,
        holder_id_hash=holder_id_hash,
        content_hash=record.content_hash,
        scope_hash=record.scope_hash,
        recorded_at=recorded_at,
    )


def import_ietf_cell(cell: IetfMemoryCell) -> MemoryBackendRecord:
    return MemoryBackendRecord(
        memory_id=cell.cell_id,
        content_hash=cell.content_hash,
        scope_hash=cell.scope_hash,
        metadata_hash="sha256:" + hash_obj(cell.model_dump(mode="json")),
        record_category="generated_memory",
    )


def _compatibility(name: str) -> BackendCompatibility:
    return next(item for item in compatibility_matrix() if item.backend_name == name)


def compatibility_matrix() -> tuple[BackendCompatibility, ...]:
    cas = BackendCapability(compare_and_set=True)
    delegated = BackendCapability(compare_and_set=False)
    rows = (
        ("openai_agents_sqlite", "OpenAI Agents SDK", BackendStatus.TRANSACTION_VERIFIED, cas,
         ("session_history", "sqlite"), ("fixture contract; live SDK version delegated",),
         "https://openai.github.io/openai-agents-python/sessions/"),
        ("openai_agents_redis", "OpenAI Agents SDK", BackendStatus.DELEGATED_VERIFICATION,
         delegated, ("session_history", "shared_workers"), ("server atomicity delegated",),
         "https://openai.github.io/openai-agents-python/sessions/"),
        ("openai_agents_sqlalchemy", "OpenAI Agents SDK", BackendStatus.DELEGATED_VERIFICATION,
         delegated, ("session_history", "sqlalchemy"), ("database behavior delegated",),
         "https://openai.github.io/openai-agents-python/sessions/sqlalchemy_session/"),
        ("openai_agents_mongodb", "OpenAI Agents SDK", BackendStatus.DELEGATED_VERIFICATION,
         delegated, ("session_history", "mongodb"), ("database behavior delegated",),
         "https://openai.github.io/openai-agents-python/sessions/"),
        ("openai_agents_dapr", "OpenAI Agents SDK", BackendStatus.DELEGATED_VERIFICATION,
         delegated, ("session_history", "dapr"), ("state-store behavior delegated",),
         "https://openai.github.io/openai-agents-python/sessions/"),
        ("openai_agents_encrypted", "OpenAI Agents SDK", BackendStatus.FIXTURE_VALIDATED,
         delegated, ("session_history", "encrypted_ttl_wrapper"),
         ("encryption implementation remains provider-owned",),
         "https://openai.github.io/openai-agents-python/sessions/encrypted_session/"),
        ("openai_sandbox_memory", "OpenAI", BackendStatus.EXPERIMENTAL, delegated,
         ("conversation_history_separated", "generated_memory"),
         ("no stable public Sandbox Memory adapter contract was verified",),
         "https://developers.openai.com/"),
        ("langgraph_store", "LangGraph", BackendStatus.FIXTURE_VALIDATED, delegated,
         ("namespace_key", "json_document", "semantic_search"),
         ("live BaseStore implementation delegated",),
         "https://docs.langchain.com/oss/python/langchain/long-term-memory"),
        ("letta_memory", "Letta", BackendStatus.FIXTURE_VALIDATED, delegated,
         ("memory_block", "archival_memory", "read_only_block"),
         ("last-write-wins block updates require external coordination",),
         "https://docs.letta.com/guides/core-concepts/memory/context-hierarchy"),
        ("mem0", "Mem0", BackendStatus.FIXTURE_VALIDATED, delegated,
         ("entity_scope", "crud", "search", "async_events"),
         ("platform and OSS API versions differ",), "https://docs.mem0.ai/api-reference"),
        ("zep_graphiti", "Zep / Graphiti", BackendStatus.FIXTURE_VALIDATED, delegated,
         ("episodes", "temporal_graph", "hybrid_search", "group_namespace"),
         ("graph extraction and deletion verification delegated",),
         "https://help.getzep.com/graphiti/getting-started/overview"),
        ("redis_reference", "Redis", BackendStatus.TRANSACTION_VERIFIED, cas,
         ("key_value", "vector_index"), ("live Redis transaction verification delegated",),
         "https://redis.io/docs/latest/develop/ai/redisvl/concepts/search-and-indexing/"),
        ("postgresql_reference", "PostgreSQL", BackendStatus.TRANSACTION_VERIFIED, cas,
         ("sql_transaction", "vector_extension"), ("extension availability delegated",),
         "https://github.com/pgvector/pgvector"),
        ("generic_vector_store", "Provider neutral", BackendStatus.DELEGATED_VERIFICATION,
         delegated, ("vector_search", "metadata_filter"),
         ("delete propagation and approximate recall are provider-specific",), "local-contract"),
        ("filesystem_markdown", "Filesystem / Markdown", BackendStatus.NATIVE, cas,
         ("contained_files", "metadata_only_markdown"),
         ("single-process reference adapter; no distributed atomicity",), "local-contract"),
        ("ietf_saihm_draft", "IETF individual draft", BackendStatus.EXPERIMENTAL,
         BackendCapability(write=False, compare_and_set=False, delete=False, search=False,
                           snapshot=False, verify_write=False, verify_delete=False),
         ("cell_import", "cell_export"),
         ("draft-00 projection only; not an IETF standard or complete implementation",),
         "https://datatracker.ietf.org/doc/draft-saihm-memory-protocol/00/"),
    )
    return tuple(
        BackendCompatibility(
            backend_name=name,
            provider=provider,
            status=status,
            capabilities=capabilities,
            semantics=semantics,
            limitations=limitations,
            documentation_reference=documentation,
        )
        for name, provider, status, capabilities, semantics, limitations, documentation in rows
    )


def adapter_catalog() -> dict[str, FixtureMemoryAdapter]:
    special = {"openai_sandbox_memory", "filesystem_markdown", "ietf_saihm_draft"}
    return {
        item.backend_name: FixtureMemoryAdapter(item)
        for item in compatibility_matrix()
        if item.backend_name not in special
    } | {"openai_sandbox_memory": OpenAISandboxMemoryAdapter()}
