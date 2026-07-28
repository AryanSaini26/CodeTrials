"""Typed, declarative Twin expressions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ExpressionOperator = Literal[
    "eq",
    "ne",
    "lt",
    "le",
    "gt",
    "ge",
    "and",
    "or",
    "not",
    "in",
    "contains",
]


class Expression(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operator: ExpressionOperator
    operands: tuple[str | int | bool, ...] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def validate_arity(self) -> Expression:
        expected = 1 if self.operator == "not" else 2
        if len(self.operands) != expected:
            raise ValueError(f"{self.operator} requires {expected} operands")
        return self


def referenced_variables(expression: Expression) -> tuple[str, ...]:
    return tuple(
        operand.removeprefix("$")
        for operand in expression.operands
        if isinstance(operand, str) and operand.startswith("$")
    )
