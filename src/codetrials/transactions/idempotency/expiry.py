"""Retention policy for idempotency evidence."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IdempotencyRetention:
    minimum_seconds: int = 86_400
    maximum_seconds: int = 2_592_000

    def validate(self, seconds: int) -> None:
        if not self.minimum_seconds <= seconds <= self.maximum_seconds:
            raise ValueError("idempotency retention is outside policy bounds")
