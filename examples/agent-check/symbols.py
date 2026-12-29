"""Generate a temporary index for a trusted Stratum installation."""

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from codeatlas.server import mcp, search_symbols

Path("sample.py").write_text(
    "".join(f"def quartz_{i:02d}():\n    return {i}\n\n" for i in range(25)),
    encoding="utf-8",
)
subprocess.run([str(Path(sys.executable).with_name("stratum")), "index", "."], check=True)


def names(args):
    return [s["name"] for s in json.loads(search_symbols(**args))["results"]]


# Establish the ranking independently with an explicit limit.
ranking = names({"query": "quartz", "limit": 25, "kind_filter": "function"})
if len(set(ranking)) != 25:
    raise ValueError("incomplete reference index")


def direct(args):
    return measured(names(args))


def measured(found):
    return {"prefix": found == ranking[: len(found)], "count": len(found)}


def trace(args):
    _, structured = asyncio.run(mcp.call_tool("search_symbols", args))
    found = [row["name"] for row in json.loads(structured["result"])["results"]]
    return {
        "admitted": True,
        "calls": [args],
        "outcome": measured(found),
    }
