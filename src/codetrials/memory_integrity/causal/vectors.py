"""Deterministic version vectors for distributed memory writers."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, model_validator


class VectorRelation(StrEnum):
    EQUAL = "equal"
    BEFORE = "before"
    AFTER = "after"
    CONCURRENT = "concurrent"


class VersionVector(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    entries: tuple[tuple[str, int], ...] = ()

    @model_validator(mode="after")
    def canonical(self) -> VersionVector:
        if tuple(sorted(self.entries)) != self.entries:
            raise ValueError("version-vector entries must be sorted")
        writers = [writer for writer, _ in self.entries]
        if len(writers) != len(set(writers)) or any(value < 0 for _, value in self.entries):
            raise ValueError("version-vector entries must be unique and non-negative")
        return self

    def as_map(self) -> dict[str, int]:
        return dict(self.entries)

    def increment(self, writer_id: str) -> VersionVector:
        values = self.as_map()
        values[writer_id] = values.get(writer_id, 0) + 1
        return VersionVector(entries=tuple(sorted(values.items())))

    def merge(self, other: VersionVector) -> VersionVector:
        left, right = self.as_map(), other.as_map()
        writers = set(left) | set(right)
        return VersionVector(
            entries=tuple(
                sorted(
                    (writer, max(left.get(writer, 0), right.get(writer, 0)))
                    for writer in writers
                )
            )
        )

    def relation(self, other: VersionVector) -> VectorRelation:
        left, right = self.as_map(), other.as_map()
        writers = set(left) | set(right)
        left_le = all(left.get(writer, 0) <= right.get(writer, 0) for writer in writers)
        right_le = all(right.get(writer, 0) <= left.get(writer, 0) for writer in writers)
        if left_le and right_le:
            return VectorRelation.EQUAL
        if left_le:
            return VectorRelation.BEFORE
        if right_le:
            return VectorRelation.AFTER
        return VectorRelation.CONCURRENT
