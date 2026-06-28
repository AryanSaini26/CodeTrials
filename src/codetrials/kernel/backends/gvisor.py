"""Stub for the gvisor-runsc backend; full behaviour is added in a later phase."""

from __future__ import annotations

from codetrials.kernel.backends._simbacked import SimBackedBackend


class GvisorBackend(SimBackedBackend):
    backend_id = "gvisor-runsc"
