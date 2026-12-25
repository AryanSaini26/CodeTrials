"""Immutable Lamport clocks for memory events."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class LamportClock(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    node_id: str
    counter: int = Field(default=0, ge=0)

    def tick(self) -> LamportClock:
        return self.model_copy(update={"counter": self.counter + 1})

    def merge(self, remote: LamportClock) -> LamportClock:
        return self.model_copy(update={"counter": max(self.counter, remote.counter) + 1})
