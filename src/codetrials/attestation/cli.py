"""Typer commands for the v4.8 attestation workspace."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from rich.console import Console

from codetrials.attestation.privacy import check_public_tree
from codetrials.attestation.reasons import all_reason_codes
from codetrials.attestation.storage import AttestationWorkspace
from codetrials.git.repo import discover_repository

app = typer.Typer(help="Verifiable runtime attestation and execution receipts.")
console = Console()


def _workspace() -> AttestationWorkspace:
    repo = discover_repository(Path.cwd(), allow_dirty=True)
    return AttestationWorkspace(repo.root)


@app.command("init")
def init_command(
    profile: Annotated[str, typer.Option("--profile")] = "fixture",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Initialize the contained, offline-first attestation workspace."""

    workspace = _workspace()
    result = workspace.init(cast("Any", profile))
    if out is not None:
        destination = workspace.safe_child(out) if not out.is_absolute() else out
        destination.mkdir(parents=True, exist_ok=True)
    console.print_json(data=result)


@app.command("status")
def status_command() -> None:
    console.print_json(data=_workspace().status())


@app.command("doctor")
def doctor_command() -> None:
    checks = _workspace().doctor()
    console.print_json(data=checks)
    if any(check["status"] == "fail" for check in checks):
        raise typer.Exit(1)


@app.command("reasons")
def reasons_command() -> None:
    for code in all_reason_codes():
        console.print(code)


@app.command("privacy-check")
def privacy_command(target: Annotated[Path | None, typer.Argument()] = None) -> None:
    workspace = _workspace()
    result = check_public_tree(target or workspace.root)
    console.print_json(data=result.to_dict())
    if result.status != "passed":
        raise typer.Exit(1)


@app.command("clean")
def clean_command(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    console.print(json.dumps(_workspace().clean(dry_run=dry_run, confirm=confirm), sort_keys=True))
