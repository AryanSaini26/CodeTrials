"""Optional append-and-fsync visited-state persistence."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import cast


class VisitedStateStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self._values: set[str] = set()
        if path is not None and path.exists():
            if path.is_symlink():
                raise ValueError("visited-state store cannot be a symlink")
            for line in path.read_text(encoding="utf-8").splitlines():
                if line:
                    raw: object = json.loads(line)
                    if isinstance(raw, dict):
                        payload = cast("dict[str, object]", raw)
                        value = payload.get("state_hash")
                        if isinstance(value, str):
                            self._values.add(value)

    def add(self, value: str) -> bool:
        if value in self._values:
            return False
        self._values.add(value)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.is_symlink():
                raise ValueError("visited-state store cannot be a symlink")
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"state_hash": value}, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        return True

    def __contains__(self, value: str) -> bool:
        return value in self._values

    def __len__(self) -> int:
        return len(self._values)
