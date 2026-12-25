"""Provider-neutral memory backend contract and fixture/reference adapters."""

from codetrials.memory_integrity.backends.adapters import (
    BackendCapability,
    BackendCompatibility,
    BackendSnapshot,
    BackendStatus,
    FilesystemMarkdownAdapter,
    FixtureMemoryAdapter,
    IetfMemoryCell,
    MemoryBackendAdapter,
    MemoryBackendRecord,
    OpenAISandboxMemoryAdapter,
    adapter_catalog,
    compatibility_matrix,
    export_ietf_cell,
    import_ietf_cell,
)

__all__ = [
    "BackendCapability",
    "BackendCompatibility",
    "BackendSnapshot",
    "BackendStatus",
    "FilesystemMarkdownAdapter",
    "FixtureMemoryAdapter",
    "IetfMemoryCell",
    "MemoryBackendAdapter",
    "MemoryBackendRecord",
    "OpenAISandboxMemoryAdapter",
    "adapter_catalog",
    "compatibility_matrix",
    "export_ietf_cell",
    "import_ietf_cell",
]
