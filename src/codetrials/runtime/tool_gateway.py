"""Runtime tool gateway configuration, proxying, enforcement, and replay."""

from __future__ import annotations

import http.client
import ipaddress
import json
import socket
import ssl
import uuid
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.risk import scan_and_redact
from codetrials.runtime.sessions import utc_now

ToolProtocol = Literal["http", "jsonrpc"]
ToolDecision = Literal["allow", "block"]


class ToolGatewayPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default: ToolDecision = "block"
    allow: list[str] = Field(default_factory=lambda: list[str]())
    block: list[str] = Field(default_factory=lambda: list[str]())


class ToolDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    protocol: ToolProtocol = "http"
    url: str
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"] = "POST"
    allowed: bool = True

    @field_validator("url")
    @classmethod
    def http_url(cls, value: str) -> str:
        parts = urlsplit(value)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.fragment
            or parts.port == 0
            or any(ord(c) < 33 for c in value)
        ):
            raise ValueError("Tools require an HTTP(S) URL without credentials")
        return value

    @field_validator("name", "url")
    @classmethod
    def value_is_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("tool gateway fields must not be blank")
        return value


class ToolGatewayConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tools: list[ToolDefinition] = Field(default_factory=lambda: list[ToolDefinition]())
    policy: ToolGatewayPolicy = Field(default_factory=ToolGatewayPolicy)


@dataclass(frozen=True, slots=True)
class ToolGatewayRecord:
    id: str
    session_id: str
    sequence: int
    timestamp: str
    protocol: ToolProtocol
    tool_name: str
    target_url: str | None
    decision: ToolDecision
    status: Literal["allowed", "blocked", "error"]
    status_code: int | None
    request_json: str
    response_text: str | None
    error: str | None


def load_tool_gateway_config(path: Path) -> ToolGatewayConfig:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("tools.yaml must be a mapping")
    config = ToolGatewayConfig.model_validate(document)
    names: set[str] = set()
    for tool in config.tools:
        if tool.name in names:
            raise ValueError(f"duplicate tool name: {tool.name}")
        names.add(tool.name)
    return config


def proxy_http_tool(
    repo_root: Path,
    config: ToolGatewayConfig,
    *,
    tool_name: str,
    payload: object,
    session_id: str | None = None,
    timeout_seconds: float = 10.0,
) -> ToolGatewayRecord:
    """Proxy a configured HTTP tool call after Runtime policy enforcement."""
    return _proxy_tool(
        repo_root,
        config,
        protocol="http",
        tool_name=tool_name,
        payload=payload,
        session_id=session_id,
        timeout_seconds=timeout_seconds,
    )


def proxy_jsonrpc_tool(
    repo_root: Path,
    config: ToolGatewayConfig,
    *,
    request: dict[str, object],
    session_id: str | None = None,
    timeout_seconds: float = 10.0,
) -> ToolGatewayRecord:
    """Proxy a JSON-RPC request where ``method`` names the configured tool."""
    method = str(request.get("method", ""))
    if not method:
        return _record(
            repo_root,
            session_id=session_id,
            protocol="jsonrpc",
            tool_name="",
            target_url=None,
            decision="block",
            status="blocked",
            status_code=None,
            request_json=_redacted_json(request, "runtime.tool.jsonrpc.request"),
            response_text=None,
            error="JSON-RPC request is missing method",
        )
    return _proxy_tool(
        repo_root,
        config,
        protocol="jsonrpc",
        tool_name=method,
        payload=request,
        session_id=session_id,
        timeout_seconds=timeout_seconds,
    )


_RESPONSE_LIMIT = 1 << 20


def _public_address(host: str, port: int) -> str:
    answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not answers:
        raise URLError("No address for tool")
    for answer in answers:
        ip = ipaddress.ip_address(str(answer[4][0]))
        if not ip.is_global or ip.is_multicast:
            raise URLError("Tool must resolve only to public addresses")
    return str(answers[0][4][0])


def _send(tool: ToolDefinition, data: bytes, timeout: float) -> tuple[int, str]:
    """Pin one checked address while retaining the original Host and TLS identity."""
    url = urlsplit(tool.url)
    host = url.hostname
    if not host or url.scheme not in {"http", "https"}:
        raise URLError("Invalid tool URL")
    tls = url.scheme == "https"
    port = url.port or (443 if tls else 80)
    ip = _public_address(host, port)
    target = (url.path or "/") + ("?" + url.query if url.query else "")
    with closing(http.client.HTTPConnection(host, port, timeout=timeout)) as client:
        client.auto_open = 0
        with socket.create_connection((ip, port), timeout=timeout) as stream:
            if tls:
                client.sock = ssl.create_default_context().wrap_socket(stream, server_hostname=host)
            else:
                client.sock = stream
            client.request(
                tool.method, target, data, {"Content-Type": "application/json", "Host": url.netloc}
            )
            with client.getresponse() as response:
                if not 200 <= response.status < 300:
                    raise HTTPError(
                        tool.url, response.status, "Tool request rejected", response.headers, None
                    )
                body = response.read(_RESPONSE_LIMIT + 1)
                if len(body) > _RESPONSE_LIMIT:
                    raise URLError("Tool response is too large")
                return response.status, body.decode("utf-8", errors="replace")


def _proxy_tool(
    repo_root: Path,
    config: ToolGatewayConfig,
    *,
    protocol: ToolProtocol,
    tool_name: str,
    payload: object,
    session_id: str | None,
    timeout_seconds: float,
) -> ToolGatewayRecord:
    tool = _tool(config, tool_name)
    request_json = _redacted_json(payload, "runtime.tool.request")
    if tool is None or tool.protocol != protocol or not _is_allowed(config, tool):
        record = _record(
            repo_root,
            session_id=session_id,
            protocol=protocol,
            tool_name=tool_name,
            target_url=tool.url if tool is not None else None,
            decision="block",
            status="blocked",
            status_code=None,
            request_json=request_json,
            response_text=None,
            error="unauthorized tool call",
        )
        return record
    data = json.dumps(payload).encode("utf-8")
    try:
        status, body = _send(tool, data, timeout_seconds)
        return _record(
            repo_root,
            session_id=session_id,
            protocol=protocol,
            tool_name=tool_name,
            target_url=tool.url,
            decision="allow",
            status="allowed",
            status_code=status,
            request_json=request_json,
            response_text=_redact_text(body, "runtime.tool.response"),
            error=None,
        )
    except (OSError, http.client.HTTPException, ValueError) as error:
        return _record(
            repo_root,
            session_id=session_id,
            protocol=protocol,
            tool_name=tool_name,
            target_url=tool.url,
            decision="allow",
            status="error",
            status_code=getattr(error, "code", None),
            request_json=request_json,
            response_text=None,
            error=_redact_text(str(error), "runtime.tool.error"),
        )


def replay_gateway_session(repo_root: Path, session_id: str) -> tuple[ToolGatewayRecord, ...]:
    path = _session_path(repo_root, session_id)
    if not path.is_file():
        raise ValueError(f"unknown gateway session: {session_id}")
    records: list[ToolGatewayRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(ToolGatewayRecord(**json.loads(line)))
    return tuple(records)


def _tool(config: ToolGatewayConfig, name: str) -> ToolDefinition | None:
    return next((tool for tool in config.tools if tool.name == name), None)


def _is_allowed(config: ToolGatewayConfig, tool: ToolDefinition) -> bool:
    if not tool.allowed or tool.name in config.policy.block:
        return False
    if config.policy.default == "allow":
        return True
    return tool.name in config.policy.allow


def _record(
    repo_root: Path,
    *,
    session_id: str | None,
    protocol: ToolProtocol,
    tool_name: str,
    target_url: str | None,
    decision: ToolDecision,
    status: Literal["allowed", "blocked", "error"],
    status_code: int | None,
    request_json: str,
    response_text: str | None,
    error: str | None,
) -> ToolGatewayRecord:
    resolved_session = session_id or f"gateway-{uuid.uuid4().hex[:12]}"
    sequence = _next_sequence(repo_root, resolved_session)
    record = ToolGatewayRecord(
        id=f"tool-{uuid.uuid4().hex[:12]}",
        session_id=resolved_session,
        sequence=sequence,
        timestamp=utc_now(),
        protocol=protocol,
        tool_name=tool_name,
        target_url=target_url,
        decision=decision,
        status=status,
        status_code=status_code,
        request_json=request_json,
        response_text=response_text,
        error=error,
    )
    _append_record(repo_root, record)
    return record


def _append_record(repo_root: Path, record: ToolGatewayRecord) -> None:
    path = _session_path(repo_root, record.session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(record), sort_keys=True) + "\n")


def _next_sequence(repo_root: Path, session_id: str) -> int:
    path = _session_path(repo_root, session_id)
    if not path.is_file():
        return 1
    lines = path.read_text(encoding="utf-8").splitlines()
    return sum(1 for line in lines if line.strip()) + 1


def _session_path(repo_root: Path, session_id: str) -> Path:
    safe = "".join(char if char.isalnum() or char in "-_" else "-" for char in session_id)
    return repo_root.resolve() / ".codetrials" / "tool-gateway" / f"{safe}.jsonl"


def _redacted_json(payload: object, source: str) -> str:
    return _redact_text(json.dumps(payload, sort_keys=True), source)


def _redact_text(text: str, source: str) -> str:
    return scan_and_redact(text, source).text
