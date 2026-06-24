"""Cloud client for uploading redacted reports to a CodeTrials backend."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.cloud.auth import CloudConfig, load_config
from codetrials.cloud.upload import UploadPayload

# A poster takes (url, token, payload) and returns the created report id/slug.
Poster = Callable[[str, str | None, dict[str, object]], str]


class CloudError(RuntimeError):
    """Raised when a cloud operation fails."""


@dataclass(frozen=True, slots=True)
class UploadResult:
    report_id: str
    visibility: str


class CloudClient:
    def __init__(
        self, config_dir: Path | None = None, *, poster: Poster | None = None
    ) -> None:
        self.config: CloudConfig = load_config(config_dir)
        self._poster = poster or _default_poster

    def status(self) -> str:
        if not self.config.configured:
            return "not configured (run: codetrials cloud login --url <backend>)"
        token = "set" if self.config.token else "none"
        return f"backend {self.config.url} · token: {token}"

    def upload(self, payload: UploadPayload, *, dry_run: bool = False) -> UploadResult:
        if dry_run:
            return UploadResult(report_id="(dry-run)", visibility=payload.visibility)
        if not self.config.configured or self.config.url is None:
            raise CloudError("no backend configured; run: codetrials cloud login --url <backend>")
        report_id = self._poster(
            f"{self.config.url.rstrip('/')}/api/v1/uploads", self.config.token, payload.body
        )
        return UploadResult(report_id=report_id, visibility=payload.visibility)


def _default_poster(url: str, token: str | None, payload: dict[str, object]) -> str:
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "codetrials"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        raise CloudError(f"upload failed: {error}") from error
    if isinstance(body, dict):
        record = cast("dict[str, object]", body)
        return str(record.get("id") or record.get("report_id") or "uploaded")
    return "uploaded"
