"""Inspect only the version marker on each fictional pending approval."""

import asyncio
import json
from pathlib import Path

from codetrials.rollback.protocol import Environment, launch

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]


async def marker(release, source):
    env = Environment(
        ROOT / ".codetrials" / "agent" / release / "bin" / "python",
        ROOT / "examples" / "agent-check" / source,
        BASE / "pins" / (release + ".txt"),
    )
    async with launch("worker", env, 100) as worker:
        saved = await worker.call("prepare", {"category": None})
        if not saved:
            raise ValueError("Missing checkpoint")
        return saved["$schemaVersion"]


async def main():
    return {
        "0.28.0_non_strict": await marker("oa0.28.0", "handoff.py"),
        "0.29.0_non_strict": await marker("oa0.29.0", "keep_workaround.py"),
        "0.29.0_strict": await marker("oa0.29.0", "handoff.py"),
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main()), indent=2))
