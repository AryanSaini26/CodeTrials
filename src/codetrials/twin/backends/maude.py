"""Experimental Maude adapter."""

from __future__ import annotations

from codetrials.twin.backends.external import ExecutableBackend


class MaudeBackend(ExecutableBackend):
    name = "maude-experimental"
    executable = "maude"
    bounded = True

    def report_limitations(self) -> tuple[str, ...]:
        return (
            "experimental_non_core_backend",
            "no_proof_claim_from_export_alone",
        )
