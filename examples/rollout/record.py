"""Verify repeated runs and export one complete representative trace per cell."""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

SHAPES = ["stable", "optional", "required", "rename"]
SCENARIOS = ["fresh_old", "fresh_new", "relist_before", "pending_wait", "pending_refresh"]
VERSIONS = ["1.29.0", "1.30.0"]


def expected_trace(scenario, shape):
    start = shape if scenario in {"fresh_new", "relist_before"} else "stable"
    events = ["tools/list=" + (shape if scenario == "fresh_new" else "stable")]
    if scenario == "relist_before":
        events.append("tools/list=" + shape)
    events.append("queued=" + start)
    if scenario.startswith("pending_"):
        events.append("list_changed received")
    if scenario == "pending_refresh":
        events.append("tools/list=" + shape)
    events.append("return=" + start)
    if scenario == "pending_wait":
        events.append("tools/list=" + shape)
    return events


def bundle(paths):
    sessions = {}
    for path in paths:
        for line in path.read_text().splitlines():
            row = json.loads(line)
            expected_fields = {
                "sdk",
                "shape",
                "scenario",
                "repeat",
                "trace",
                "generation",
                "outcome",
                "protocol",
                "py",
                "new_accepted_by_old",
                "old_accepted_by_new",
            }
            if set(row) != expected_fields or type(row["repeat"]) is not int:
                raise ValueError("Use only complete public fixture records")
            key = row["sdk"], row["shape"], row["scenario"], row.pop("repeat")
            if key in sessions:
                raise ValueError(f"Duplicate measurement {key}")
            sessions[key] = row
    cells = []
    for sdk, shape, scenario in itertools.product(VERSIONS, SHAPES, SCENARIOS):
        runs = [sessions.pop((sdk, shape, scenario, i)) for i in range(1, 6)]
        row = runs[0]
        if any(r != row for r in runs):
            raise ValueError(f"Inconsistent runs for {sdk}, {shape}, {scenario}")
        risk = shape in {"rename", "required"}
        new = scenario in {"fresh_new", "relist_before"}
        expected = "rejected" if risk and scenario == "pending_refresh" else "accepted"
        if (
            row["trace"] != expected_trace(scenario, shape)
            or row["generation"] != [shape if new else "stable"]
            or row["outcome"] != expected
            or row["old_accepted_by_new"] is not (not risk)
            or row["new_accepted_by_old"] is not (shape != "rename")
            or row["protocol"] != "2025-11-25"
            or row["py"] != "3.12.16"
        ):
            raise ValueError(
                f"Unexpected evidence for {sdk}, {shape}, {scenario}. Review before publishing."
            )
        cells.append({"runs": len(runs), **row})
    if sessions:
        raise ValueError("Unexpected extra observations")
    return cells


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Use record.py sdk129.ndjson sdk130.ndjson")
    # Only public, reviewed synthetic sessions belong in this file.
    cells = bundle([Path(arg) for arg in sys.argv[1:]])
    print("window.rolloutRuns = [")
    for row in cells:
        print("  " + json.dumps(row, separators=(",", ":")) + ",")
    print("];")
