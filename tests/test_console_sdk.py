# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: console SDK (Python + TypeScript)."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def test_python_sdk_methods_exist() -> None:
    sdk_dir = _REPO / "sdk" / "python"
    sys.path.insert(0, str(sdk_dir))
    try:
        from codetrials_console import ConsoleClient
    finally:
        sys.path.remove(str(sdk_dir))
    client = ConsoleClient(base_url="http://localhost:8080")
    for method in (
        "init_console", "build_console_state", "validate_console_state", "get_console_setup",
        "list_console_sessions", "get_console_session", "list_console_incidents",
        "get_console_incident", "get_console_trust", "get_console_evidence",
        "verify_console_linked_proofs", "get_console_recommended_actions",
    ):
        assert callable(getattr(client, method)), method


def test_typescript_sdk_present() -> None:
    ts = _REPO / "sdk" / "typescript" / "src" / "console.ts"
    text = ts.read_text(encoding="utf-8")
    for method in (
        "initConsole", "buildConsoleState", "validateConsoleState", "getConsoleSetup",
        "listConsoleSessions", "getConsoleSession", "listConsoleIncidents", "getConsoleIncident",
        "getConsoleTrust", "getConsoleEvidence", "verifyConsoleLinkedProofs",
        "getConsoleRecommendedActions",
    ):
        assert method in text, method
    index = _REPO / "sdk" / "typescript" / "src" / "index.ts"
    assert "./console.js" in index.read_text(encoding="utf-8")
