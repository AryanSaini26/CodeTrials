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
        "--fail-on-rejection", action="store_true", help="Exit 1 on a blocked comparison"
    )
    flags = parser.parse_args(args)
    if not (flags.samples or flags.catalog):
        parser.error("Supply samples or --catalog")
    if flags.old_catalog and not flags.catalog:
        parser.error("--old-catalog needs --catalog")
    if (flags.replay or flags.repro) and not flags.samples:
        parser.error("--replay and --repro require a sample file")
    try:
        from .check import InputProblem, inspect_release
    except ImportError:
        print("Install codetrials[mcp] to run check-release.", file=sys.stderr)
        return 2
    try:
        report, example = inspect_release(
            flags.samples, flags.catalog, flags.old_catalog, flags.replay
        )
        if flags.repro and example is not None:
            with os.fdopen(
                os.open(flags.repro, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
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
    return int(flags.fail_on_rejection and report["verdict"] == "block")
