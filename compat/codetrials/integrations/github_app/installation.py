"""GitHub App installation metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast


@dataclass(frozen=True, slots=True)
class Installation:
    id: int
    account: str | None
    repositories: tuple[str, ...] = field(default_factory=tuple)


def parse_installation(payload: dict[str, object]) -> Installation | None:
    """Extract installation metadata from a webhook payload, if present."""
    raw = payload.get("installation")
    if not isinstance(raw, dict):
        return None
    record = cast("dict[str, object]", raw)
    account = record.get("account")
    login = None
    if isinstance(account, dict):
        login_value = cast("dict[str, object]", account).get("login")
        login = login_value if isinstance(login_value, str) else None
    repos: list[str] = []
    raw_repos = payload.get("repositories")
    if isinstance(raw_repos, list):
        for entry in cast("list[object]", raw_repos):
            if isinstance(entry, dict):
                name = cast("dict[str, object]", entry).get("full_name")
                if isinstance(name, str):
                    repos.append(name)
    return Installation(
        id=int(cast("int", record.get("id", 0))),
        account=login,
        repositories=tuple(repos),
    )
