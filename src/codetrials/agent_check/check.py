"""Compare two tool stacks with direct controls and repeated fresh workers."""

from __future__ import annotations

import asyncio
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.agent_check.verdict import mismatches, same
from codetrials.rollback.protocol import Environment, Object, Unavailable, launch, pack


class Request(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,47}$")
    arguments: Object
    expect: Object | None
    admitted: bool = True


class Suite(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    review: bool = False
    requests: list[Request] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def check_requests(self) -> Self:
        if len({r.name for r in self.requests}) != len(self.requests):
            raise ValueError("Duplicate request label")
        if any(not r.admitted and r.expect is not None for r in self.requests):
            raise ValueError("Schema rejection requires a rejected direct call")
        return self


async def observe(
    suite: Suite, side: str, env: Environment, timeout: float
) -> tuple[Object, list[Object]]:
    async with launch(side, env, timeout) as worker:
        rows: list[Object] = []
        for req in suite.requests:
            control = await worker.call("direct", req.arguments)
            if not same(control, req.expect):
                raise Unavailable(f"{side} {req.name} direct control changed")
            trace = await worker.call("trace", req.arguments)
            errors = mismatches(req.model_dump(), suite.review, trace)
            rows.append({"changes": errors, "trace": trace})
        return worker.evidence, rows


async def compare(
    suite: Suite, old: Environment, new: Environment, repeats: int, timeout: float
) -> Object:
    async def repeat(side: str, env: Environment) -> tuple[Object, list[Object]]:
        first = await observe(suite, side, env, timeout)
        for _ in range(1, repeats):
            if pack(await observe(suite, side, env, timeout)) != pack(first):
                raise Unavailable(f"{side} results varied across fresh workers")
        return first

    # Let each sibling close its own pipes even when the other fails during startup.
    left, right = await asyncio.gather(
        repeat("old", old), repeat("new", new), return_exceptions=True
    )
    if isinstance(left, BaseException):
        raise left
    if isinstance(right, BaseException):
        raise right
    old_build, before = left
    new_build, after = right
    cases: list[Object] = []
    for req, a, b in zip(suite.requests, before, after, strict=True):
        prior, current = a["changes"], b["changes"]
        if prior:
            status = "still_failing" if current else "repaired"
        else:
            status = "regressed" if current else "passed"
        cases.append({"name": req.name, "status": status, "old": prior, "new": current})
    return {
        "format": "codetrials.agent-check.v1",
        "status": "failed" if any(item["new"] for item in cases) else "passed",
        "repeats": repeats,
        "review": suite.review,
        "environments": {"old": old_build, "new": new_build},
        "requests": cases,
    }
