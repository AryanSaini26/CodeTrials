"""Versioned input, deterministic JSON differences and dated review guidance."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Any, Literal, Self, cast

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from codetrials.rollback.protocol import Object, pack


def utc(value: str) -> str:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("Expected a UTC timestamp with second precision")
    datetime.fromisoformat(value)
    return value


type Timestamp = Annotated[str, AfterValidator(utc)]
type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
type Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,47}$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Proposal(Record):
    label: Text
    author: Text
    revision: Text
    contribution: Text
    source: Text | None = None


class Case(Record):
    id: Key
    title: Text
    input: Object
    left: Object | None = None
    right: Object | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def paired(self) -> Self:
        if (self.left is None) != (self.right is None):
            raise ValueError("Include both outcomes or neither")
        return self


class Decision(Record):
    scope: Text
    version: Text
    by: Text
    source: Text
    at: Timestamp
    retired: Timestamp | None = None
    status: Literal["proposed", "accepted"]
    note: Text
    input: Object
    expected: Object

    @model_validator(mode="after")
    def dates(self) -> Self:
        if self.retired and self.at >= self.retired:
            raise ValueError("A decision cannot be retired before it exists")
        return self


class Archive(Record):
    history: list[Decision] = Field(default_factory=list[Decision], max_length=256)


class Comparison(Archive):
    format: Literal["codetrials.compare.v1"]
    title: Text
    scope: Text
    version: Text
    as_of: Timestamp
    basis: Literal["source", "recorded", "example"]
    left: Proposal
    right: Proposal
    cases: list[Case] = Field(min_length=1, max_length=64)
    related: list[Proposal] = Field(default_factory=list[Proposal], max_length=8)

    @model_validator(mode="after")
    def distinct(self) -> Self:
        if len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError("Duplicate case ID")
        if len({pack(case.input) for case in self.cases}) != len(self.cases):
            raise ValueError("Duplicate case input")
        if self.left.label == self.right.label:
            raise ValueError("Distinct proposal labels are required")
        return self


def first(left: Any, right: Any, path: str = "") -> str | None:
    """JSON Pointer. Inspect status first, then field names in lexical order."""
    if isinstance(left, dict) and isinstance(right, dict):
        a, b = cast(Object, left), cast(Object, right)
        for key in sorted(a.keys() | b.keys(), key=lambda k: (k != "status", k)):
            child = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in a or key not in b:
                return child
            pointer = first(a[key], b[key], child)
            if pointer is not None:
                return pointer
    elif isinstance(left, list) and isinstance(right, list):
        aa, bb = cast(list[Any], left), cast(list[Any], right)
        for index in range(max(len(aa), len(bb))):
            child = f"{path}/{index}"
            if index >= min(len(aa), len(bb)):
                return child
            pointer = first(aa[index], bb[index], child)
            if pointer is not None:
                return pointer
    elif pack(cast(object, left)) != pack(cast(object, right)):
        return path
    return None


def guidance(case: Case, decisions: list[Decision]) -> Object:
    key = pack(case.input)
    relevant = [d for d in decisions if pack(d.input) == key]
    expected = {pack(d.expected) for d in relevant if d.status == "accepted"}
    if not expected:
        state = "proposed" if relevant else "open"
    elif len(expected) > 1:
        state = "conflict"
    elif pack(case.right) in expected:
        state = "both" if pack(case.left) in expected else "right"
    else:
        state = "left" if pack(case.left) in expected else "neither"
    return {"guidance": state, "history": [d.model_dump(exclude_none=True) for d in relevant]}


def rank(case: Case) -> tuple[bool, int, str]:
    # Separate acceptance-policy changes from differences within the same outcome.
    return first(case.left, case.right) != "/status", len(pack(case.input)), case.id


def current(suite: Comparison) -> list[Decision]:
    return [
        d.model_copy(update={"retired": None})
        for d in suite.history
        if d.scope == suite.scope
        and d.version == suite.version
        and d.at <= suite.as_of
        and (d.retired is None or d.retired > suite.as_of)
    ]


def include_previous(suite: Comparison) -> Comparison:
    """Replay exact approved inputs even if a later author omitted them."""
    cases = list(suite.cases)
    ids = {item.id for item in cases}
    inputs = {pack(item.input) for item in cases}
    number = 0
    for decision in current(suite):
        key = pack(decision.input)
        if decision.status != "accepted" or key in inputs:
            continue
        number += 1
        while f"prior-{number}" in ids:
            number += 1
        inputs.add(key)
        cases.append(
            Case(id=f"prior-{number}", title=f"Earlier review {number}", input=decision.input)
        )
    return Comparison.model_validate({**suite.model_dump(), "cases": cases})


def report(suite: Comparison, builds: Object | None = None) -> Object:
    active = current(suite)
    rows: list[Object] = []
    for item in suite.cases:
        if item.left is None or item.right is None:
            raise ValueError("Missing outcomes. Supply two adapters or both recorded results")
        rows.append(
            {
                **item.model_dump(exclude_none=True),
                "path": first(item.left, item.right),
                **guidance(item, active),
            }
        )
    differences = [item for item in suite.cases if first(item.left, item.right) is not None]
    result = suite.model_dump(exclude={"history", "cases", "format"}, exclude_none=True)
    result.update(
        format="codetrials.comparison-report.v1",
        cases=rows,
        differences=len(differences),
        witness=min(differences, key=rank).id if differences else None,
    )
    if builds:
        result.update(basis="adapter", builds=builds)
    return result
