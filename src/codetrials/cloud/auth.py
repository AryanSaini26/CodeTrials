"""Local cloud configuration: backend URL and API token."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class CloudConfig:
    url: str | None
    token: str | None

    @property
    def configured(self) -> bool:
        return bool(self.url)


def _config_path(config_dir: Path | None) -> Path:
    return (config_dir or Path.home() / ".codetrials") / "cloud.json"


def load_config(config_dir: Path | None = None) -> CloudConfig:
    path = _config_path(config_dir)
    if not path.is_file():
        return CloudConfig(url=None, token=None)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return CloudConfig(url=None, token=None)
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    return CloudConfig(url=_opt(data.get("url")), token=_opt(data.get("token")))


def save_config(config: CloudConfig, config_dir: Path | None = None) -> None:
    path = _config_path(config_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"url": config.url, "token": config.token}, indent=2), encoding="utf-8"
    )


def _opt(value: object) -> str | None:
    return None if value is None else str(value)
