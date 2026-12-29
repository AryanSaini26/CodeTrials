"""Optional comparison of trusted local adapters via the existing bounded worker."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AsyncExitStack
from typing import Any, cast

from codetrials.fixes.review import Case, Comparison, first, rank
from codetrials.rollback.protocol import Environment, Object, Unavailable, Worker, launch, pack


def deletions(value: Any) -> Iterator[Any]:
    if isinstance(value, dict):
        record = cast(Object, value)
        for key in sorted(record):
            yield {k: v for k, v in record.items() if k != key}
            for replacement in deletions(record[key]):
                yield {**record, key: replacement}
    elif isinstance(value, list):
        items = cast(list[Any], value)
        for i, item in enumerate(items):
            yield items[:i] + items[i + 1 :]
            for replacement in deletions(item):
                yield [*items[:i], replacement, *items[i + 1 :]]


async def measure(workers: list[Worker], value: Object) -> tuple[Object, Object] | None:
    results: list[Object] = []
    for worker in workers:
        got = await worker.call("observe", value)
        if got is None:
            return None  # explicitly out of domain, never a rejection
        results.append(got)
    if pack(results[0]) != pack(results[2]) or pack(results[1]) != pack(results[3]):
        raise Unavailable("observations varied across independent processes")
    return results[0], results[1]


async def run(
    suite: Comparison, left: Environment, right: Environment, budget: int, timeout: float
) -> tuple[Comparison, Object]:
    async with AsyncExitStack() as stack:
        workers: list[Worker] = []
        for side, env in [("left", left), ("right", right)] * 2:
            workers.append(await stack.enter_async_context(launch(side, env, timeout)))
        for i in (0, 1):
            if workers[i].evidence != workers[i + 2].evidence:
                raise Unavailable("adapter environment changed between launches")
        cases: list[Case] = []
        for case in suite.cases:
            results = await measure(workers, case.input)
            if results is None:
                raise Unavailable("a supplied case was outside the adapter domain")
            # Source-based notes are not observations from the current code.
            cases.append(
                Case(
                    id=case.id,
                    title=case.title,
                    input=case.input,
                    left=results[0],
                    right=results[1],
                )
            )
        different = [c for c in cases if first(c.left, c.right) is not None]
        probes = 0
        if different and budget:
            original = min(different, key=rank)
            current = original.input
            while probes < budget:
                for candidate in deletions(current):
                    probes += 1
                    pair = await measure(workers, candidate)
                    if pair and pack(pair) == pack([original.left, original.right]):
                        current = candidate
                        break
                    if probes == budget:
                        break
                else:
                    break
            if current is not original.input:
                if len(cases) >= 64 or any(case.id == "reduced" for case in cases):
                    raise ValueError("Reserve one row named reduced when using reduction")
                cases.append(
                    Case(
                        id="reduced",
                        title="Reduced input",
                        note=f"Reduced {original.id} while retaining both outcomes.",
                        input=current,
                        left=original.left,
                        right=original.right,
                    )
                )
        builds = {
            "left": workers[0].evidence,
            "right": workers[1].evidence,
            "processes_per_side": 2,
            "deletion_probes": probes,
        }
        return Comparison.model_validate({**suite.model_dump(), "cases": cases}), builds
