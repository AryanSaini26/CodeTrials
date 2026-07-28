"""Finite and explicitly bounded Operational Twin type declarations."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DomainType(StrEnum):
    BOOLEAN = "boolean"
    ENUM = "enum"
    BOUNDED_INTEGER = "bounded_integer"
    BOUNDED_SET = "bounded_set"
    BOUNDED_SEQUENCE = "bounded_sequence"
    FINITE_MAP = "finite_map"
    RESOURCE_VERSION = "resource_version"
    PERMISSION_SET = "permission_set"
    AUTHORITY_BUDGET = "authority_budget"
    STATUS = "status"
    CLOCK_BUCKET = "clock_bucket"
    IDENTIFIER_HASH = "identifier_hash"
    OPAQUE_CATEGORY = "opaque_category"


class TypeDeclaration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    domain_type: DomainType
    enum_values: tuple[str, ...] = ()
    minimum: int | None = None
    maximum: int | None = None
    max_items: int | None = Field(default=None, ge=0)
    key_domain_size: int | None = Field(default=None, ge=1)
    unknown_allowed: bool = True

    @model_validator(mode="after")
    def finite_domain(self) -> TypeDeclaration:
        if self.domain_type in {
            DomainType.ENUM,
            DomainType.STATUS,
            DomainType.OPAQUE_CATEGORY,
        } and (not self.enum_values or len(set(self.enum_values)) != len(self.enum_values)):
            raise ValueError("finite categorical domains require unique enum_values")
        if self.domain_type in {
            DomainType.BOUNDED_INTEGER,
            DomainType.RESOURCE_VERSION,
            DomainType.AUTHORITY_BUDGET,
            DomainType.CLOCK_BUCKET,
        } and (
            self.minimum is None
            or self.maximum is None
            or self.minimum > self.maximum
        ):
            raise ValueError("bounded numeric domains require valid minimum and maximum")
        if self.domain_type in {
            DomainType.BOUNDED_SET,
            DomainType.BOUNDED_SEQUENCE,
            DomainType.PERMISSION_SET,
        } and self.max_items is None:
            raise ValueError("bounded collection domains require max_items")
        if self.domain_type is DomainType.FINITE_MAP and (
            self.max_items is None or self.key_domain_size is None
        ):
            raise ValueError("finite maps require max_items and key_domain_size")
        return self
