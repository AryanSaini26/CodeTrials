"""Backend lookup. Resolves a backend id to a concrete ``ExecutionBackend``.

Backends are imported lazily so that a missing optional dependency (Docker, runsc,
firecracker) never breaks ``import codetrials.kernel``. Unavailable backends still
construct — they report their unavailability via ``is_available`` and fall back where the
plan permits.
"""

from __future__ import annotations

from codetrials.kernel.backends.availability import (
    backend_availability,
)
from codetrials.kernel.backends.base import ExecutionBackend
from codetrials.kernel.model import EXECUTION_BACKENDS


class BackendNotFoundError(ValueError):
    pass


def get_backend(backend_id: str) -> ExecutionBackend:
    if backend_id not in EXECUTION_BACKENDS:
        raise BackendNotFoundError(f"unknown backend {backend_id!r}")
    if backend_id == "local-sim":
        from codetrials.kernel.backends.local_sim import LocalSimBackend

        return LocalSimBackend()
    if backend_id == "local-container":
        from codetrials.kernel.backends.local_container import LocalContainerBackend

        return LocalContainerBackend()
    if backend_id == "hardened-container":
        from codetrials.kernel.backends.hardened_container import HardenedContainerBackend

        return HardenedContainerBackend()
    if backend_id == "gvisor-runsc":
        from codetrials.kernel.backends.gvisor import GvisorBackend

        return GvisorBackend()
    if backend_id == "firecracker-microvm":
        from codetrials.kernel.backends.firecracker import FirecrackerBackend

        return FirecrackerBackend()
    raise BackendNotFoundError(f"no implementation for backend {backend_id!r}")


def resolve_backend(backend_id: str, *, fallback: str = "local-sim") -> ExecutionBackend:
    """Return the requested backend, or the fallback when it is unavailable.

    The fallback never silently upgrades isolation: it only ever steps *down* to
    ``local-sim``, which is always available and clearly labels itself as soft isolation.
    """
    availability = backend_availability(backend_id)
    if availability.available:
        return get_backend(backend_id)
    return get_backend(fallback)
