"""Fixture object-store participant with generation/ETag preconditions."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exchange.common import hash_obj


@dataclass(frozen=True, slots=True)
class ObjectVersion:
    key_hash: str
    etag: str
    generation: int
    value_hash: str


class FixtureObjectStore:
    def __init__(self) -> None:
        self._objects: dict[str, ObjectVersion] = {}

    def put(
        self,
        key_hash: str,
        value_hash: str,
        *,
        expected_etag: str | None = None,
        expected_generation: int | None = None,
    ) -> ObjectVersion:
        current = self._objects.get(key_hash)
        if expected_etag is not None and (
            current is None or current.etag != expected_etag
        ):
            raise ValueError("object ETag precondition failed")
        if expected_generation is not None and (
            current is None or current.generation != expected_generation
        ):
            raise ValueError("object generation precondition failed")
        generation = 1 if current is None else current.generation + 1
        version = ObjectVersion(
            key_hash=key_hash,
            etag=hash_obj({
                "key_hash": key_hash,
                "value_hash": value_hash,
                "generation": generation,
            }),
            generation=generation,
            value_hash=value_hash,
        )
        self._objects[key_hash] = version
        return version
