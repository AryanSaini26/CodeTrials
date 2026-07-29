"""TLC adapter."""

from __future__ import annotations

from codetrials.twin.backends.external import ExecutableBackend


class TLCBackend(ExecutableBackend):
    name = "tlc"
    executable = "tlc"
    bounded = False
