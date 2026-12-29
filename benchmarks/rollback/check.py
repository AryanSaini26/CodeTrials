"""Compare exact top-level shape, actual direct decisions, and saving through the other worker."""

import asyncio
import json
import sys
from pathlib import Path

from codetrials.rollback.check import Case, measure
from codetrials.rollback.protocol import Environment, launch

BASE = Path(__file__).resolve().parent
DEMO = BASE.parents[1] / "examples/rollback"


async def evaluate(name, case, left, right, expected):
    def env(adapter):
        return Environment(Path(sys.executable), adapter.with_suffix(".py"))

    async with launch("old", env(left), 10) as old, launch("new", env(right), 10) as new:
        result = await measure(case, old, new)
        a = await old.call("prepare", case.input)
        b = await new.call("prepare", case.input)
        assert a and b
        shape = a.keys() != b.keys()
        direct = any(
            row.status in ("rejected", "changed")
            for row in result.rows
            if row.route in ("old-new", "new-old")
        )
        assert result.outcome != "inconclusive"
        observed = result.outcome == "failed"
        assert observed == expected, (name, result)
        print(f"{name:12} {int(expected):6} {int(shape):5} {int(direct):6} {int(observed):6}")
        return [int(shape), int(direct), int(observed)]


async def main():
    print("Case         Fault? Shape Direct Replay")
    cases = json.loads((BASE / "cases.json").read_text())
    for broken in (True, False):
        scores = []
        for name, sample in cases.items():
            release = "release" if broken else "compatible"
            scores.append(
                await evaluate(
                    name, Case.model_validate(sample), BASE / "legacy", BASE / release, broken
                )
            )
        for name, old, new in [
            ("plan", "plan_reader", "proposed_plan" if broken else "plan_reader"),
            ("priority", "old_job" if broken else "preserving_job", "new_job"),
        ]:
            sample = Case.model_validate_json((DEMO / f"{name}.json").read_bytes())
            scores.append(await evaluate(name, sample, DEMO / old, DEMO / new, broken))
        total = [sum(column) for column in zip(*scores, strict=True)]
        print("Detections" if broken else "False alarms", total)
        assert total == ([5, 3, 6] if broken else [5, 0, 0])


if __name__ == "__main__":
    asyncio.run(main())
