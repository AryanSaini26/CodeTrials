"""Typed state variables with explicit unknown representation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.twin.ir.types import DomainType, TypeDeclaration

ScalarValue = bool | int | str


class StateValue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["known", "unknown", "uncertain"]
    value: ScalarValue | tuple[ScalarValue, ...] | None = None
    uncertainty_category: str | None = None
    permissive: Literal[False] = False

    @model_validator(mode="after")
    def coherent(self) -> StateValue:
        if self.status == "known" and self.value is None:
            raise ValueError("known state requires a value")
        if self.status != "known" and self.value is not None:
            raise ValueError("unknown or uncertain state cannot assert a value")
        if self.status != "known" and self.uncertainty_category is None:
            raise ValueError("unknown or uncertain state requires an uncertainty category")
        return self


class StateVariable(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    variable_id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    declaration: TypeDeclaration
    value: StateValue
    source_category: Literal["fixture", "synthetic", "modeled", "observed"]
    version: int = Field(ge=1)


def value_in_domain(variable: StateVariable) -> bool:
    value = variable.value.value
    if variable.value.status != "known":
        return variable.declaration.unknown_allowed
    declaration = variable.declaration
    if declaration.domain_type is DomainType.BOOLEAN:
        return isinstance(value, bool)
    if declaration.domain_type in {
        DomainType.ENUM,
        DomainType.STATUS,
        DomainType.OPAQUE_CATEGORY,
    }:
        return isinstance(value, str) and value in declaration.enum_values
    if declaration.domain_type in {
        DomainType.BOUNDED_INTEGER,
        DomainType.RESOURCE_VERSION,
        DomainType.AUTHORITY_BUDGET,
        DomainType.CLOCK_BUCKET,
    }:
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and declaration.minimum is not None
            and declaration.maximum is not None
            and declaration.minimum <= value <= declaration.maximum
        )
    if declaration.domain_type in {
        DomainType.BOUNDED_SET,
        DomainType.BOUNDED_SEQUENCE,
        DomainType.PERMISSION_SET,
        DomainType.FINITE_MAP,
    }:
        return isinstance(value, tuple) and (
            declaration.max_items is not None and len(value) <= declaration.max_items
        )
    return isinstance(value, str)
