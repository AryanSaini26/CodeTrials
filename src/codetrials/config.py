"""Load and validate CodeTrials YAML configuration."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import cast

import yaml
from pydantic import ValidationError

from codetrials.schemas import SuiteConfig

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class ConfigError(ValueError):
    """Raised when a suite cannot be read or validated."""


def load_suite(path: Path) -> SuiteConfig:
    """Load a suite file, interpolate environment references, and validate it."""
    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ConfigError(f"could not read suite {path}: {error}") from error

    try:
        parsed = cast(object, yaml.safe_load(raw_text))
    except yaml.YAMLError as error:
        raise ConfigError(f"invalid YAML in {path}: {error}") from error

    if not isinstance(parsed, dict):
        raise ConfigError(f"suite {path} must contain a YAML mapping at its root")

    try:
        interpolated = _interpolate(cast(dict[object, object], parsed))
        return SuiteConfig.model_validate(interpolated)
    except (ConfigError, ValidationError) as error:
        if isinstance(error, ConfigError):
            raise
        raise ConfigError(_format_validation_error(path, error)) from error


def _interpolate(value: object) -> object:
    if isinstance(value, str):
        return _ENV_PATTERN.sub(_replace_env, value)
    if isinstance(value, list):
        return [_interpolate(item) for item in cast(list[object], value)]
    if isinstance(value, dict):
        result: dict[str, object] = {}
        for key, item in cast(dict[object, object], value).items():
            if not isinstance(key, str):
                raise ConfigError("all YAML mapping keys must be strings")
            result[key] = _interpolate(item)
        return result
    return value


def _replace_env(match: re.Match[str]) -> str:
    name = match.group(1)
    if name not in os.environ:
        raise ConfigError(f"environment variable {name!r} is not set")
    return os.environ[name]


def _format_validation_error(path: Path, error: ValidationError) -> str:
    lines = [f"invalid suite {path}:"]
    for detail in error.errors(include_url=False):
        location = ".".join(str(part) for part in detail["loc"])
        lines.append(f"  {location}: {detail['msg']}")
    return "\n".join(lines)
