"""Bounded, local JSON transport with a separate process and scratch area per release."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import signal
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, cast

from pydantic import BaseModel, ConfigDict

type Object = dict[str, Any]
LIMIT = 262144


class Unavailable(Exception):
    """Only static diagnostic labels reach stdout or CI."""


def pack(value: object) -> bytes:
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def _unique(items: list[tuple[str, Any]]) -> Object:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON key")
    return result


def parse(data: bytes) -> Object:
    if len(data) > LIMIT:
        raise ValueError("Object too large")
    result: object = json.loads(data.decode(), object_pairs_hook=_unique)
    if not isinstance(result, dict) or len(pack(cast(Object, result))) > LIMIT:
        raise ValueError("Expected a bounded JSON object")
    return cast(Object, result)


def read(path: Path) -> bytes:
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Input too large")
    return data


class Build(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    python: str
    packages: dict[str, str]
    adapter: str

    def describe(self, pins: Path | None) -> Object:
        selected = {
            "pydantic",
            "pydantic-ai-slim",
            "prefect",
            "openai-agents",
            "codetrials",
            "fastmcp",
            "fastmcp-slim",
            "mcp",
            "fastapi",
        }
        evidence: Object = {
            "python": self.python,
            "adapter_sha256": self.adapter,
            "installed_sha256": hashlib.sha256(pack(self.packages)).hexdigest(),
            "versions": {
                k: v
                for k, v in self.packages.items()
                if k in selected and re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", v)
            },
        }
        if pins:
            content = read(pins)
            pinned: dict[str, str] = {}
            for line in content.decode().splitlines():
                line = line.split("#")[0].strip()
                if not line:
                    continue
                match = re.fullmatch(r"([\w.-]+)==([\w.+!-]+)", line)
                if not match:
                    raise Unavailable("invalid pin file, expected package==version lines")
                name = re.sub(r"[-_.]+", "-", match[1].lower())
                if name in pinned or self.packages.get(name) != match[2]:
                    raise Unavailable("duplicate or mismatched package pin")
                pinned[name] = match[2]
            if not pinned:
                raise Unavailable("empty pin file")
            evidence.update(pins_sha256=hashlib.sha256(content).hexdigest(), pins=len(pinned))
        return evidence


@dataclass(frozen=True)
class Environment:
    python: Path
    adapter: Path
    pins: Path | None = None


@dataclass
class Worker:
    process: asyncio.subprocess.Process
    timeout: float
    evidence: Object
    side: str

    async def receive(self) -> Object:
        assert self.process.stdout is not None
        return parse(await self.process.stdout.readline())

    async def call(self, operation: str, value: Object) -> Object | None:
        assert self.process.stdin is not None
        try:
            async with asyncio.timeout(self.timeout):
                # Preserve insertion order for adapters which inspect it.
                self.process.stdin.write(
                    json.dumps([operation, value], allow_nan=False).encode() + b"\n"
                )
                await self.process.stdin.drain()
                result = await self.receive()
                return cast(Object | None, result["value"])
        except (OSError, ValueError, KeyError, RecursionError) as error:
            reason = "timeout" if isinstance(error, TimeoutError) else "adapter error"
            raise Unavailable(f"{self.side} {operation} {reason}") from None


@asynccontextmanager
async def launch(side: str, env: Environment, timeout: float) -> AsyncGenerator[Worker]:
    with TemporaryDirectory(prefix="codetrials-") as scratch:
        clean = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
        clean.update(HOME=scratch, TMPDIR=scratch, TMP=scratch, TEMP=scratch, PATH=os.defpath)
        try:
            # Do not resolve Python symlinks. The venv is selected by the executable path.
            process = await asyncio.create_subprocess_exec(
                str(env.python.absolute()),
                "-I",
                "-B",
                str(Path(__file__).with_name("worker.py")),
                str(env.adapter.absolute()),
                cwd=scratch,
                env=clean,
                start_new_session=os.name == "posix",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                limit=LIMIT + 1,
            )
        except OSError:
            raise Unavailable(f"{side} interpreter unavailable") from None
        worker = Worker(process, timeout, {}, side)
        try:
            try:
                raw = await asyncio.wait_for(worker.receive(), timeout=timeout)
                worker.evidence = Build.model_validate(raw).describe(env.pins)
            except (OSError, ValueError, RecursionError) as error:
                reason = "timeout" if isinstance(error, TimeoutError) else "setup failed"
                raise Unavailable(f"{side} {reason}") from None
            yield worker
        finally:
            if os.name == "posix":
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
            elif process.returncode is None:
                process.kill()
            await process.wait()
