"""Scaffold and check CodeTrials self-hosted / cloud deployments."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

TARGETS = ("docker-compose", "self-hosted")

_COMPOSE = """\
# CodeTrials minimal deployment. See docs/self-hosted.md.
services:
  server:
    image: python:3.12-slim
    ports:
      - "8765:8765"
    env_file: .env
    command: ["sh", "-c", "pip install codetrials && \
uvicorn codetrials_cloud.app:app_factory --factory --host 0.0.0.0 --port 8765"]
"""

_SELF_HOSTED_COMPOSE = """\
# CodeTrials self-hosted stack. See deploy/self-hosted/README.md for the full
# version with Postgres, MinIO, and Redis.
services:
  server:
    image: python:3.12-slim
    ports:
      - "8765:8765"
    env_file: .env
    command: ["sh", "-c", "pip install codetrials && \
uvicorn codetrials_cloud.app:app_factory --factory --host 0.0.0.0 --port 8765"]
  runner:
    image: python:3.12-slim
    env_file: .env
    command: ["sh", "-c", "pip install codetrials && codetrials queue run"]
"""

_ENV = """\
# CodeTrials deployment configuration. Copy and edit as needed.
CODETRIALS_CLOUD_DB=/data/cloud.db
"""

_README = """\
# CodeTrials deployment

```bash
cp example.env .env
docker compose up
codetrials cloud login --url http://localhost:8765
```

Local and private by default. No source code leaves the deployment.
"""


@dataclass(frozen=True, slots=True)
class DeployCheck:
    name: str
    ok: bool
    detail: str


def init_deployment(target: str, out_dir: Path) -> Path:
    """Scaffold deployment files for ``target`` into ``out_dir``."""
    if target not in TARGETS:
        raise ValueError(f"unknown target {target!r}; choose one of: {', '.join(TARGETS)}")
    directory = out_dir / target
    directory.mkdir(parents=True, exist_ok=True)
    compose = _SELF_HOSTED_COMPOSE if target == "self-hosted" else _COMPOSE
    (directory / "docker-compose.yml").write_text(compose, encoding="utf-8")
    (directory / "example.env").write_text(_ENV, encoding="utf-8")
    (directory / "README.md").write_text(_README, encoding="utf-8")
    return directory


def check_deployment(directory: Path) -> tuple[DeployCheck, ...]:
    """Verify a deployment directory has the required files."""
    checks: list[DeployCheck] = []
    for required in ("docker-compose.yml", "example.env"):
        path = directory / required
        checks.append(DeployCheck(required, path.is_file(), str(path)))
    return tuple(checks)


def deploy_doctor(directory: Path) -> tuple[DeployCheck, ...]:
    """Diagnose deployment prerequisites (Docker, compose file, env)."""
    checks = list(check_deployment(directory))
    docker = shutil.which("docker")
    checks.append(DeployCheck("docker", docker is not None, docker or "docker not found on PATH"))
    env_file = directory / ".env"
    checks.append(
        DeployCheck(
            ".env",
            env_file.is_file(),
            "present" if env_file.is_file() else "copy example.env to .env",
        )
    )
    return tuple(checks)
