"""Command-line entry point. Keep optional SDK imports off the hot path."""

import argparse
import json
import os
import sys
from pathlib import Path


def main(args: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="codetrials check-release",
        description="Check local MCP replies both ways and inspect tool lists.",
    )
    parser.add_argument(
        "samples", nargs="?", type=Path, help="Old and new object schemas with replies"
    )
    parser.add_argument("--catalog", type=Path, help="Candidate tool list as an object with tools")
    parser.add_argument("--old-catalog", type=Path, help="Optional previous tool list")
    parser.add_argument(
        "--replay", action="store_true", help="Also run five in-memory SDK schedules per reply"
    )
    parser.add_argument(
        "--repro",
        type=Path,
        help="Save the first failing pair including raw samples to a NEW private file",
    )
    parser.add_argument(
        "--plan-replies",
        action="store_true",
        help="Generate counterexamples for flat output schemas across two tool lists",
    )
    parser.add_argument("--tool", help="Limit reply planning to one named tool")
    parser.add_argument(
        "--shared-repro",
        type=Path,
        help="Write a NEW private sample accepted by both contracts for the selected tool",
    )
    parser.add_argument(
        "--fail-on-rejection", action="store_true", help="Exit 1 on a blocked comparison"
    )
    parser.add_argument(
        "--session-history", type=Path, help="Replay tools/list and tools/call captures in memory"
    )
    parser.add_argument(
        "--adjacent-only", action="store_true", help="Gate only neighbors of a bridge release"
    )
    flags = parser.parse_args(args)
    if flags.adjacent_only and not flags.session_history:
        parser.error("--adjacent-only requires --session-history")
    if flags.session_history and (
        flags.samples or flags.catalog or flags.old_catalog or flags.plan_replies
    ):
        parser.error("Check --session-history separately from catalogs and samples")
    if not (flags.samples or flags.catalog or flags.session_history):
        parser.error("Supply samples, --catalog or --session-history")
    if flags.old_catalog and not flags.catalog:
        parser.error("--old-catalog needs --catalog")
    if flags.plan_replies:
        if flags.samples or flags.replay or not flags.old_catalog:
            parser.error("--plan-replies needs both catalogs. Replay a saved fixture separately.")
        if (flags.repro or flags.shared_repro) and not flags.tool:
            parser.error("Choose a single --tool to save a planner fixture")
        if flags.repro and flags.shared_repro:
            parser.error("Choose one of --repro or --shared-repro")
    elif flags.tool is not None or flags.shared_repro:
        parser.error("--tool and --shared-repro require --plan-replies")
    elif (flags.replay or flags.repro) and not flags.samples:
        parser.error("--replay and --repro require a sample file")
    try:
        from .check import InputProblem, inspect_plan, inspect_release
    except ImportError:
        print("Install codetrials[mcp] to run check-release.", file=sys.stderr)
        return 2
    try:
        if flags.session_history:
            from .retained import inspect_history

            report = inspect_history(flags.session_history, flags.adjacent_only)
            example = None
        elif flags.plan_replies:
            report, example = inspect_plan(
                flags.old_catalog, flags.catalog, flags.tool, bool(flags.shared_repro)
            )
        else:
            report, example = inspect_release(
                flags.samples, flags.catalog, flags.old_catalog, flags.replay
            )
        destination = flags.repro or flags.shared_repro
        if destination and example is not None:
            with os.fdopen(
                os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                "w",
                encoding="utf-8",
            ) as handle:
                # Use compact Unicode so the reduced input still fits the original size limit.
                json.dump(example, handle, ensure_ascii=False, separators=(",", ":"))
            report["reproducer_written"] = True
    except InputProblem as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError:
        print("Cannot read input or create a new private reproducer file.", file=sys.stderr)
        return 2
    except Exception:
        # SDK ExceptionGroups and schema exceptions can contain complete input documents.
        print(
            "Invalid JSON, unsupported schema or incomplete SDK session. Check your fixtures.",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(report, indent=2))
    if report["verdict"] == "review":
        return 2
    return int(flags.fail_on_rejection and report["verdict"] == "block")
