"""Apalache bounded model-checking adapter."""

from __future__ import annotations

from codetrials.twin.backends.base import BackendRequest
from codetrials.twin.backends.external import ExecutableBackend


class ApalacheBackend(ExecutableBackend):
    name = "apalache"
    executable = "apalache-mc"
    bounded = True

    def command(self, request: BackendRequest) -> tuple[str, ...]:
        bound = request.bound or 10
        return (self.executable, "check", f"--length={bound}", "-")
