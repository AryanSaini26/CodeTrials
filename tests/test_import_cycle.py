"""Regression tests for the results <-> runtime <-> db import cycle.

These import modules cold in a fresh interpreter (subprocess) so an accidental
re-introduction of the eager cross-layer import is caught regardless of the
order pytest happens to import things in-process.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

# Each was, at some point, an entry point that triggered the cycle when imported
# first in a cold interpreter.
_COLD_IMPORTS = (
    "codetrials.results",
    "codetrials.db",
    "codetrials.demo.scenarios",
    "codetrials.verify",
    "codetrials.runtime",
)


@pytest.mark.parametrize("module", _COLD_IMPORTS)
def test_cold_import_does_not_cycle(module: str) -> None:
    result = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "circular import" not in result.stderr
