"""Monotonic per-resource fencing tokens."""

from __future__ import annotations


class FencingRegistry:
    def __init__(self) -> None:
        self._tokens: dict[str, int] = {}

    def issue(self, resource_hash: str) -> int:
        token = self._tokens.get(resource_hash, 0) + 1
        self._tokens[resource_hash] = token
        return token

    def current(self, resource_hash: str) -> int:
        return self._tokens.get(resource_hash, 0)

    def verify(self, resource_hash: str, token: int) -> bool:
        return token > 0 and token == self.current(resource_hash)

    def require_current(self, resource_hash: str, token: int) -> None:
        if not self.verify(resource_hash, token):
            raise ValueError("stale fencing token")
