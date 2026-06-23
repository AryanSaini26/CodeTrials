"""Minimal GitHub REST client for mining merged pull requests.

Uses only the standard library. Network access is injected via an ``opener``
callable so tests can supply canned responses, and responses are cached on disk
to avoid repeated calls and to be friendly to rate limits.
"""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

_API = "https://api.github.com"
Opener = Callable[[str, dict[str, str]], bytes]


class GitHubError(RuntimeError):
    """Raised when GitHub data cannot be retrieved."""


@dataclass(frozen=True, slots=True)
class PullRequest:
    number: int
    title: str
    body: str
    base_sha: str
    merge_commit_sha: str
    merged_at: str
    files: tuple[str, ...] = field(default_factory=tuple)


def default_opener(url: str, headers: dict[str, str]) -> bytes:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return cast(bytes, response.read())
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise GitHubError(
                "GitHub rate limit reached; set GITHUB_TOKEN or try again later"
            ) from error
        raise GitHubError(f"GitHub request failed ({error.code}): {url}") from error
    except urllib.error.URLError as error:
        raise GitHubError(f"GitHub request failed: {error.reason}") from error


def fetch_merged_pull_requests(
    repo: str,
    *,
    limit: int = 20,
    token: str | None = None,
    opener: Opener | None = None,
    cache_dir: Path | None = None,
) -> tuple[PullRequest, ...]:
    """Return up to ``limit`` recently merged pull requests for ``owner/name``."""
    if "/" not in repo:
        raise GitHubError(f"invalid repository {repo!r}; expected owner/name")
    fetch = _caching_opener(opener or default_opener, cache_dir)
    headers = _headers(token)
    listing_url = (
        f"{_API}/repos/{repo}/pulls"
        f"?state=closed&sort=updated&direction=desc&per_page={min(100, max(limit * 2, limit))}"
    )
    raw = json.loads(fetch(listing_url, headers).decode("utf-8"))
    if not isinstance(raw, list):
        raise GitHubError("unexpected GitHub response for pull request list")

    pulls: list[PullRequest] = []
    for entry in cast("list[object]", raw):
        if not isinstance(entry, dict):
            continue
        pull = cast("dict[str, object]", entry)
        if not pull.get("merged_at"):
            continue
        number = int(cast(int, pull.get("number", 0)))
        files = _fetch_files(repo, number, headers, fetch)
        pulls.append(
            PullRequest(
                number=number,
                title=str(pull.get("title") or ""),
                body=str(pull.get("body") or ""),
                base_sha=_nested_sha(pull.get("base")),
                merge_commit_sha=str(pull.get("merge_commit_sha") or ""),
                merged_at=str(pull.get("merged_at") or ""),
                files=files,
            )
        )
        if len(pulls) >= limit:
            break
    return tuple(pulls)


def _fetch_files(
    repo: str, number: int, headers: dict[str, str], fetch: Opener
) -> tuple[str, ...]:
    url = f"{_API}/repos/{repo}/pulls/{number}/files?per_page=100"
    raw = json.loads(fetch(url, headers).decode("utf-8"))
    if not isinstance(raw, list):
        return ()
    names: list[str] = []
    for entry in cast("list[object]", raw):
        if isinstance(entry, dict):
            filename = cast("dict[str, object]", entry).get("filename")
            if isinstance(filename, str):
                names.append(filename)
    return tuple(names)


def _nested_sha(value: object) -> str:
    if isinstance(value, dict):
        sha = cast("dict[str, object]", value).get("sha")
        if isinstance(sha, str):
            return sha
    return ""


def _headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "codetrials",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _caching_opener(opener: Opener, cache_dir: Path | None) -> Opener:
    if cache_dir is None:
        return opener
    cache_dir.mkdir(parents=True, exist_ok=True)

    def cached(url: str, headers: dict[str, str]) -> bytes:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        path = cache_dir / f"{key}.json"
        if path.is_file():
            return path.read_bytes()
        data = opener(url, headers)
        path.write_bytes(data)
        return data

    return cached
