"""Alloy bounded structural-model adapter."""

from __future__ import annotations

from codetrials.twin.backends.external import ExecutableBackend


class AlloyBackend(ExecutableBackend):
    name = "alloy"
    executable = "alloy"
    bounded = True
