"""Stub for the firecracker-microvm backend; full behaviour is added in a later phase."""

from __future__ import annotations

from codetrials.kernel.backends._simbacked import SimBackedBackend


class FirecrackerBackend(SimBackedBackend):
    backend_id = "firecracker-microvm"
