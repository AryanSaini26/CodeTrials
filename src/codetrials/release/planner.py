"""Find concrete separating replies and a common reply for flat MCP object contracts.

A reply can fail on one missing field, one rejected value or one extra field.
With no dependencies between fields the fewest-key witness needs only the source
requirements and at most one extra key. An overlap needs the union of requirements.
"""

import json
from dataclasses import dataclass
from typing import Any, Protocol, cast

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from .session import Object


class _Validator(Protocol):
    def is_valid(self, value: Any, /) -> bool: ...


def _validator(schema: Object) -> _Validator:
    return Draft202012Validator(schema)


class Unsupported(ValueError):
    """Only fixed reason codes are emitted. Never log schema fragments."""


def _require(condition: bool, reason: str = "unsupported_schema") -> None:
    if not condition:
        raise Unsupported(reason)


def _mapping(value: Any) -> Object:
    _require(isinstance(value, dict))
    return cast(Object, value)


def _scalar(v: Any) -> bool:
    return v is None or isinstance(v, str | bool) or (type(v) is int and abs(v) <= 2**53 - 1)


@dataclass
class Contract:
    schema: Object
    fields: dict[str, Object]
    required: set[str]
    open: bool

    @classmethod
    def read(cls, data: Any) -> "Contract":
        raw = _mapping(data)
        _require(
            len(json.dumps(raw, ensure_ascii=False, separators=(",", ":")).encode()) <= 12288,
            "schema_too_large",
        )
        _require(raw.get("type") == "object")
        _require(
            raw.keys()
            <= {"type", "title", "description", "properties", "additionalProperties", "required"}
        )
        props = _mapping(raw.get("properties", {}))
        _require(len(props) <= 64, "too_many_fields")
        _require(
            isinstance(raw.get("additionalProperties", True), bool)
            or raw.get("additionalProperties") == {}
        )
        for name, value in props.items():
            _require(name not in {"$ref", "$id", "$schema", "$dynamicRef", "$recursiveRef"})
            p = _mapping(value)
            _require(p.keys() <= {"type", "title", "description", "const", "enum", "default"})
            _require(p.get("type") in ("integer", "number", "string", "boolean", "null"))
            _require(not ("enum" in p and "const" in p))
            _require(_scalar(p.get("default")) and _scalar(p.get("const")))
            choices: list[Any] = p.get("enum", [])
            if "enum" in p:
                _require(isinstance(p["enum"], list) and 1 <= len(choices) <= 32)
                _require(all(_scalar(i) for i in choices))
        try:
            Draft202012Validator.check_schema(raw)
        except SchemaError as error:
            raise Unsupported("invalid_schema") from error
        required: set[str] = set(raw.get("required", []))
        _require(required <= props.keys())
        return cls(raw, props, required, raw.get("additionalProperties") is not False)

    def accepts(self, name: str, value: Any) -> bool:
        if name not in self.fields:
            return self.open
        return _validator(self.fields[name]).is_valid(value)


@dataclass
class Plan:
    upgrade: Object | None
    rollback: Object | None
    shared: Object | None

    def fixture(self, old: Object, new: Object, common: bool = False) -> Object:
        if common and self.shared is None:
            raise Unsupported("no_common_reply")
        # Even disjoint schemas have a valid representative for each version.
        replies = [self.shared if common or r is None else r for r in (self.upgrade, self.rollback)]
        return {
            "old": {"schema": old, "reply": replies[0]},
            "new": {"schema": new, "reply": replies[1]},
        }


def _representatives(a: Contract, b: Contract, key: str) -> list[Any]:
    # Enumerated constants split each primitive domain into singletons and
    # the remainder. One fresh string and integer cover their remainders.
    # Fractional enum values are outside this grammar.
    constants: list[Any] = []
    for contract in (a, b):
        p = contract.fields.get(key, {})
        constants.extend(p.get("enum", []))
        if "const" in p:
            constants.append(p["const"])
    n = 1
    while any(type(v) is int and v == n for v in constants):
        n += 1
    s = "ok"
    while s in constants:
        s += "_"
    return [*constants, n, s, None, False, True, 0.5]


def plan(old: Any, new: Any) -> Plan:
    a, b = Contract.read(old), Contract.read(new)
    names = sorted(a.fields.keys() | b.fields.keys())
    extra = "extra"
    while extra in names:
        extra += "_"
    # Other undeclared names have exactly the same pair of policies.
    choices: dict[str, dict[tuple[bool, bool], Any]] = {}
    for key in [*names, extra]:
        partition: dict[tuple[bool, bool], Any] = {}
        for value in _representatives(a, b, key):
            partition.setdefault((a.accepts(key, value), b.accepts(key, value)), value)
        choices[key] = partition

    def separate(source: Contract, target: Contract, side: int) -> Object | None:
        base: Object = {}
        for key in sorted(source.required):
            for state, value in choices[key].items():
                if state[side]:
                    base[key] = value
                    break
            else:
                raise Unsupported("empty_contract")
        if target.required - source.required:
            return base
        state = (side == 0, side == 1)
        for key in sorted(choices, key=lambda k: k not in source.required):
            if state in choices[key]:
                return {**base, key: choices[key][state]}
        return None

    upgrade, rollback = separate(a, b, 0), separate(b, a, 1)
    required = sorted(a.required | b.required)
    shared = (
        {k: choices[k][True, True] for k in required}
        if all((True, True) in choices[k] for k in required)
        else None
    )
    for sample, expected in (
        (upgrade, (True, False)),
        (rollback, (False, True)),
        (shared, (True, True)),
    ):
        if sample is not None:
            acceptance = tuple(_validator(c.schema).is_valid(sample) for c in (a, b))
            if expected != acceptance:
                raise RuntimeError("Planner and validator disagree")
    return Plan(upgrade, rollback, shared)
