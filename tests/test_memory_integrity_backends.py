from __future__ import annotations

from pathlib import Path

from codetrials.memory_integrity.backends import (
    BackendStatus,
    FilesystemMarkdownAdapter,
    IetfMemoryCell,
    MemoryBackendAdapter,
    MemoryBackendRecord,
    OpenAISandboxMemoryAdapter,
    adapter_catalog,
    compatibility_matrix,
    export_ietf_cell,
    import_ietf_cell,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _record(version: int = 1, *, category: str = "generated_memory") -> MemoryBackendRecord:
    return MemoryBackendRecord(
        memory_id="mem-fixture",
        content_hash=HASH_A,
        scope_hash=HASH_B,
        metadata_hash=HASH_C,
        version=version,
        record_category=category,
    )


def test_provider_neutral_contract_and_catalog_cover_required_adapters() -> None:
    catalog = adapter_catalog()
    expected = {
        "openai_agents_sqlite",
        "openai_agents_redis",
        "openai_agents_sqlalchemy",
        "openai_agents_mongodb",
        "openai_agents_dapr",
        "openai_agents_encrypted",
        "openai_sandbox_memory",
        "langgraph_store",
        "letta_memory",
        "mem0",
        "zep_graphiti",
        "redis_reference",
        "postgresql_reference",
        "generic_vector_store",
    }
    assert expected.issubset(catalog)
    assert all(isinstance(adapter, MemoryBackendAdapter) for adapter in catalog.values())


def test_read_write_cas_search_snapshot_export_and_delete() -> None:
    adapter = adapter_catalog()["openai_agents_sqlite"]
    original = _record()
    replacement = _record(2)
    assert adapter.write(original)
    assert adapter.read(original.memory_id) == original
    assert adapter.verify_write(original)
    assert adapter.search(scope_hash=HASH_B) == (original,)
    assert not adapter.compare_and_set(original.memory_id, 9, replacement)
    assert adapter.compare_and_set(original.memory_id, 1, replacement)
    assert adapter.snapshot(captured_at="2026-08-01T16:00:00Z").versions == (
        (original.memory_id, 2, HASH_A),
    )
    assert adapter.export() == (replacement,)
    assert adapter.delete(original.memory_id)
    assert adapter.verify_delete(original.memory_id)


def test_unsupported_cas_is_reported_honestly() -> None:
    adapter = adapter_catalog()["mem0"]
    assert adapter.write(_record())
    assert not adapter.compare_and_set("mem-fixture", 1, _record(2))
    assert not adapter.detect_backend().capabilities.compare_and_set
    assert adapter.report_limitations()


def test_sandbox_history_and_generated_memory_are_separate() -> None:
    adapter = OpenAISandboxMemoryAdapter()
    history = _record(category="conversation_history")
    generated = _record().model_copy(update={"memory_id": "mem-generated"})
    assert adapter.write(history)
    assert adapter.write(generated)
    assert adapter.read_history("mem-fixture") == history
    assert adapter.read("mem-fixture") is None
    assert adapter.export() == (generated,)
    assert adapter.detect_backend().status is BackendStatus.EXPERIMENTAL


def test_filesystem_markdown_adapter_is_contained_and_verifiable(tmp_path: Path) -> None:
    adapter = FilesystemMarkdownAdapter(tmp_path / "memory")
    record = _record()
    assert adapter.write(record)
    assert adapter.verify_write(record)
    text = (tmp_path / "memory" / "mem-fixture.md").read_text()
    assert HASH_A in text
    assert adapter.delete(record.memory_id)
    assert adapter.verify_delete(record.memory_id)


def test_experimental_ietf_import_export_is_hash_only_and_round_trips() -> None:
    cell = export_ietf_cell(
        _record(), holder_id_hash=HASH_C, recorded_at="2026-08-01T16:01:00Z"
    )
    assert isinstance(cell, IetfMemoryCell)
    assert cell.experimental
    imported = import_ietf_cell(cell)
    assert imported.memory_id == "mem-fixture"
    assert imported.content_hash == HASH_A
    assert "not an IETF standard" in cell.limitations[0]


def test_compatibility_matrix_has_all_status_vocabulary_and_honest_docs() -> None:
    rows = compatibility_matrix()
    names = {row.backend_name for row in rows}
    assert {"filesystem_markdown", "ietf_saihm_draft"}.issubset(names)
    assert {row.status for row in rows}.issubset(set(BackendStatus))
    assert all(row.documentation_reference and row.limitations for row in rows)
    draft = next(row for row in rows if row.backend_name == "ietf_saihm_draft")
    assert draft.status is BackendStatus.EXPERIMENTAL
    assert not draft.capabilities.write
