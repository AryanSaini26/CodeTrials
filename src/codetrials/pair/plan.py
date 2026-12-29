"""One reviewer-defined obligation, independent of any of the four implementations."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.rollback.protocol import pack, parse, read

type Label = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")]
type Commit = Annotated[str, Field(pattern=r"^([0-9a-f]{40}|[0-9a-f]{64})$")]
type Scalar = int | float | bool | str
type Value = Scalar | list[Scalar]
type Command = Annotated[list[Annotated[str, Field(min_length=1)]], Field(min_length=1)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Step(Strict):
    operation: Label
    value: Value


class Sample(Strict):
    id: Label
    inputs: dict[Label, Value] = Field(min_length=1)
    steps: list[Step] = Field(min_length=1, max_length=32)


class Probe(Strict):
    file: Label
    target: str
    sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Plan(Strict):
    version: Literal["codetrials.pair.v1"]
    base: Commit
    a: Commit
    b: Commit
    files: list[Probe] = Field(max_length=16)
    build: Command | None
    run: Command
    repeats: int = Field(ge=1, le=10)
    tolerance: float = Field(ge=0)
    cases: list[Sample] = Field(min_length=1, max_length=256)


def load(path: Path) -> tuple[Plan, dict[str, bytes]]:
    plan = Plan.model_validate(parse(read(path)))
    if len({plan.base, plan.a, plan.b}) != 3:
        raise ValueError("Use three distinct commits")
    if len({case.id for case in plan.cases}) != len(plan.cases):
        raise ValueError("Duplicate case ID")
    for i, case in enumerate(plan.cases):
        if len({step.operation for step in case.steps}) != len(case.steps):
            raise ValueError("Give each step a distinct operation name")
        for other in plan.cases[:i]:
            if same_inputs(other, case):
                raise ValueError("Duplicate input. Use repeats to check stability.")
    files: dict[str, bytes] = {}
    for probe in plan.files:
        if (
            not re.fullmatch(
                r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]*/)*[A-Za-z0-9_][A-Za-z0-9_.-]*", probe.target
            )
            or probe.target in files
        ):
            raise ValueError("Use distinct relative probe paths")
        data = read(path.parent / probe.file)
        if hashlib.sha256(data).hexdigest() != probe.sha256:
            raise ValueError("Probe SHA-256 differs from the plan")
        files[probe.target] = data
    return plan, files


def equal(x: Value, y: Value, tolerance: float) -> bool:
    if isinstance(x, list) and isinstance(y, list):
        return len(x) == len(y) and all(equal(a, b, tolerance) for a, b in zip(x, y, strict=True))
    if isinstance(x, bool) or isinstance(y, bool):
        return x is y
    if isinstance(x, int | float) and isinstance(y, int | float):
        return abs(x - y) <= tolerance if tolerance else x == y
    return type(x) is type(y) and x == y


def same_inputs(left: Sample, right: Sample) -> bool:
    return left.inputs.keys() == right.inputs.keys() and all(
        equal(x, right.inputs[key], 0) for key, x in left.inputs.items()
    )


def observe(plan: Plan, stdout: bytes) -> list[Sample]:
    """Only explicit tagged records count. A missing value is never a match."""
    rows = [
        Sample.model_validate(parse(line.removeprefix(b"CODETRIALS ")))
        for line in stdout.splitlines()
        if line.startswith(b"CODETRIALS ")
    ]
    by_id = {row.id: row for row in rows}
    if len(rows) != len(plan.cases) or len(by_id) != len(rows):
        raise ValueError("Expected one observation per case")
    ordered: list[Sample] = []
    for expected in plan.cases:
        actual = by_id.get(expected.id)
        if not actual or not same_inputs(expected, actual):
            raise ValueError("Missing case or changed inputs")
        if [s.operation for s in expected.steps] != [s.operation for s in actual.steps]:
            raise ValueError("Missing or out-of-order steps")
        ordered.append(actual)
    return ordered


def differences(expected: Sample, actual: Sample, tolerance: float) -> list[str]:
    return [
        want.operation
        for want, got in zip(expected.steps, actual.steps, strict=True)
        if not equal(want.value, got.value, tolerance)
    ]


def digest(plan: Plan) -> str:
    return hashlib.sha256(pack(plan.model_dump())).hexdigest()
