"""Stub for the hardened-container backend; full behaviour is added in a later phase."""

from __future__ import annotations

from codetrials.kernel.backends._simbacked import SimBackedBackend


class HardenedContainerBackend(SimBackedBackend):
    backend_id = "hardened-container"
