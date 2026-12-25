"""A tiny injectable HTTP transport so integrations are testable offline.

Production code uses :func:`urllib_post`; tests pass a fake ``Transport`` and no
network call is made.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status: int
    body: str


class IntegrationError(RuntimeError):
    """Raised when an outbound integration cannot complete."""


class Transport(Protocol):
    def __call__(
        self, url: str, *, data: bytes, headers: dict[str, str], method: str
    ) -> HttpResponse: ...


def _empty_calls() -> list[dict[str, object]]:
    return []


@dataclass(frozen=True, slots=True)
class RecordingTransport:
    """Captures requests instead of sending them (for tests/dry runs)."""

    status: int = 200
    body: str = "ok"
    calls: list[dict[str, object]] = field(default_factory=_empty_calls)

    def __call__(
        self, url: str, *, data: bytes, headers: dict[str, str], method: str
    ) -> HttpResponse:
        self.calls.append(
            {"url": url, "data": data.decode("utf-8"), "headers": headers, "method": method}
        )
        return HttpResponse(self.status, self.body)


def urllib_post(
    url: str, *, data: bytes, headers: dict[str, str], method: str = "POST"
) -> HttpResponse:
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return HttpResponse(int(response.status), response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return HttpResponse(int(error.code), error.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise IntegrationError(f"request to {url} failed: {error}") from error


def post_json(
    url: str,
    payload: dict[str, object],
    *,
    headers: dict[str, str] | None = None,
    transport: Transport | None = None,
    method: str = "POST",
) -> HttpResponse:
    send = transport or urllib_post
    body = json.dumps(payload).encode("utf-8")
    final_headers = {"Content-Type": "application/json", **(headers or {})}
    return send(url, data=body, headers=final_headers, method=method)
