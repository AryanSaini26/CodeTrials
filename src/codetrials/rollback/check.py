"""Compare application decisions across restart, upgrade, rollback and retry."""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import AsyncExitStack
from dataclasses import dataclass, field, replace
from typing import Any, Literal, Self, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.rollback.protocol import Environment, Object, Unavailable, Worker, launch, pack

type Policy = Literal["retry", "read", "unsupported"]


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    input: Object
    expect: Object = Field(min_length=1)
    old: Object = Field(default_factory=dict)
    new: Object = Field(default_factory=dict)
    upgrade: Policy = "retry"
    rollback: Policy = "retry"

    @model_validator(mode="after")
    def check(self) -> Self:
        if self.upgrade == self.rollback == "unsupported":
            raise ValueError("Allow at least one path")
        if self.expect.keys() & (self.old.keys() | self.new.keys()):
            raise ValueError("A rule may only be defined once")
        for name in self.expect.keys() | self.old.keys() | self.new.keys():
            if not re.fullmatch("[a-z][a-z0-9_]{0,47}", name):
                raise ValueError("Expected public lower-case rule labels")
        return self


@dataclass(frozen=True)
class Row:
    route: str
    status: str
    stage: str
    rules: tuple[str, ...] = ()
    # Compared privately across repeats. Never emit observed values or digests.
    observed: bytes = field(default=b"", repr=False)


def compare(route: str, stage: str, facts: Object | None, expected: Object) -> Row:
    if facts is None:
        return Row(route, "rejected", stage)
    changed = tuple(
        sorted(
            key
            for key, value in expected.items()
            if key not in facts or pack(facts[key]) != pack(value)
        )
    )
    observations = pack({k: facts[k] for k in changed if k in facts})
    return Row(route, "changed" if changed else "passed", stage, changed, observations)


@dataclass(frozen=True)
class Observation:
    rows: tuple[Row, ...]
    builds: dict[str, Object]

    @property
    def outcome(self) -> str:
        if any(row.status != "passed" for row in self.rows[:2]):
            return "inconclusive"
        if any(row.status in {"changed", "rejected"} for row in self.rows[2:]):
            return "failed"
        return "passed"

    def report(self) -> Object:
        return {
            "status": self.outcome,
            "environments": self.builds,
            "routes": [
                dict(route=row.route, status=row.status, stage=row.stage, rules=row.rules)
                for row in self.rows
            ],
        }


async def handoff(
    origin: Worker, destination: Worker, data: Object, case: Case, mode: Policy
) -> list[Row]:
    control = origin is destination
    route = f"{origin.side}-{destination.side}"
    back = route + "-" + origin.side
    own = case.expect | (case.new if origin.side == "new" else case.old)
    if not control and mode == "unsupported":
        return [Row(route, "excluded", "policy"), Row(back, "excluded", "policy")]
    facts = await destination.call("observe", data)
    first = compare(route, "read", facts, own if control else case.expect)
    if mode != "retry":
        return [first] if control else [first, Row(back, "excluded", mode)]
    if first.status != "passed":
        return [first] if control else [first, Row(back, "blocked", "read")]
    saved = await destination.call("retry", data)
    if saved is None:
        final = Row(back, "rejected", "retry")
    else:
        final = compare(back, "restore", await origin.call("observe", saved), own)
    if control:
        return [replace(final, route=route)]
    return [first, final]


async def measure(case: Case, old: Worker, new: Worker) -> Observation:
    old_data = await old.call("prepare", case.input)
    new_data = await new.call("prepare", case.input)
    rows: list[Row] = []
    controls: list[tuple[Worker, Object | None, Policy]] = [
        (old, old_data, case.rollback),
        (new, new_data, case.upgrade),
    ]
    for worker, value, mode in controls:
        if value is None:
            rows.append(Row(f"{worker.side}-{worker.side}", "rejected", "prepare"))
        else:
            rows.extend(await handoff(worker, worker, value, case, mode))
    if all(row.status == "passed" for row in rows):
        assert old_data is not None and new_data is not None
        rows.extend(await handoff(old, new, old_data, case, case.upgrade))
        rows.extend(await handoff(new, old, new_data, case, case.rollback))
    return Observation(tuple(rows), {"old": old.evidence, "new": new.evidence})


def _deletions(data: Any) -> Iterator[Any]:
    """Single member deletions, including nested objects and array elements."""
    if isinstance(data, dict):
        data = cast(Object, data)
        for key in data:
            other = data.copy()
            del other[key]
            yield other
        for key, value in data.items():
            for item in _deletions(value):
                yield {**data, key: item}
    if isinstance(data, list):
        data = cast(list[Any], data)
        for i in range(len(data)):
            yield data[:i] + data[i + 1 :]
        for i, value in enumerate(data):
            for item in _deletions(value):
                yield [*data[:i], item, *data[i + 1 :]]


@dataclass(frozen=True)
class Result:
    observation: Observation
    witness: Case
    probes: int
    exhausted: bool


async def run(case: Case, old: Environment, new: Environment, timeout: float, limit: int) -> Result:
    async def start(stack: AsyncExitStack) -> tuple[Worker, Worker]:
        first = await stack.enter_async_context(launch("old", old, timeout))
        second = await stack.enter_async_context(launch("new", new, timeout))
        return first, second

    # Discard both processes before replay to detect unstable decisions.
    async with AsyncExitStack() as stack:
        initial = await measure(case, *await start(stack))
    current = case
    probes = 0
    exhausted = False
    async with AsyncExitStack() as stack:
        workers = await start(stack)
        if await measure(case, *workers) != initial:
            raise Unavailable("unstable replay")
        if initial.outcome == "failed" and limit:
            while probes < limit:
                for value in _deletions(current.input):
                    candidate = current.model_copy(update={"input": value})
                    probes += 1
                    if await measure(candidate, *workers) == initial:
                        current = candidate
                        break
                    if probes >= limit:
                        break
                else:
                    exhausted = True
                    break
    if current != case:
        async with AsyncExitStack() as stack:
            if await measure(current, *await start(stack)) != initial:
                raise Unavailable("reduced input did not reproduce in a fresh process")
    return Result(initial, current, probes, exhausted)
