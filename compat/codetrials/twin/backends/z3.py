"""Z3 SMT-LIB bounded constraint adapter."""

from __future__ import annotations

from codetrials.twin.backends.external import ExecutableBackend


class Z3Backend(ExecutableBackend):
    name = "z3"
    executable = "z3"
    bounded = True
