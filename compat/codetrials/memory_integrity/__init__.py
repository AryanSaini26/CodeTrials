"""CodeTrials v5.1 verifiable memory-integrity foundation."""

from codetrials.memory_integrity.config import MemoryConfig, MemoryProfile
from codetrials.memory_integrity.sdk import MemoryIntegrityClient
from codetrials.memory_integrity.storage import MemoryWorkspace

SCHEMA_VERSION = "5.1"

__all__ = [
    "SCHEMA_VERSION",
    "MemoryConfig",
    "MemoryIntegrityClient",
    "MemoryProfile",
    "MemoryWorkspace",
]
