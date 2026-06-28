"""Stub for the local-container backend; full behaviour is added in a later phase."""

from __future__ import annotations

from codetrials.kernel.backends._simbacked import SimBackedBackend


class LocalContainerBackend(SimBackedBackend):
    backend_id = "local-container"
