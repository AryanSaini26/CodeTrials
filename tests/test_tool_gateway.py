from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar, cast

import pytest
import yaml

from codetrials.runtime.tool_gateway import (
    load_tool_gateway_config,
    proxy_http_tool,
    proxy_jsonrpc_tool,
    replay_gateway_session,
)


class _Handler(BaseHTTPRequestHandler):
    seen_payloads: ClassVar[list[dict[str, object]]] = []

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        self.seen_payloads.append(cast("dict[str, object]", payload))
        body = json.dumps({"ok": True, "received": payload}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return


def test_tool_gateway_validates_config_and_proxies_http(tmp_path: Path) -> None:
    server, url = _server()
    try:
        config = _config(tmp_path, url)

        record = proxy_http_tool(
            tmp_path,
            config,
            tool_name="safe.echo",
            payload={"message": "hello"},
            session_id="gateway-demo",
        )

        assert record.status == "allowed"
        assert record.protocol == "http"
        assert record.status_code == 200
        assert record.response_text is not None
        assert "hello" in record.response_text
        assert _Handler.seen_payloads[-1] == {"message": "hello"}
    finally:
        server.shutdown()
        server.server_close()


def test_tool_gateway_blocks_unauthorized_call_without_forwarding(tmp_path: Path) -> None:
    server, url = _server()
    before = len(_Handler.seen_payloads)
    try:
        config = _config(tmp_path, url)

        record = proxy_http_tool(
            tmp_path,
            config,
            tool_name="danger.delete",
            payload={"path": "README.md"},
            session_id="gateway-blocked",
        )

        assert record.status == "blocked"
        assert record.decision == "block"
        assert record.error == "unauthorized tool call"
        assert len(_Handler.seen_payloads) == before
    finally:
        server.shutdown()
        server.server_close()


def test_tool_gateway_proxies_jsonrpc_and_replays_records(tmp_path: Path) -> None:
    server, url = _server()
    try:
        config = _config(tmp_path, url)

        record = proxy_jsonrpc_tool(
            tmp_path,
            config,
            request={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "safe.rpc",
                "params": {"text": "hello"},
            },
            session_id="gateway-rpc",
        )
        replay = replay_gateway_session(tmp_path, "gateway-rpc")

        assert record.status == "allowed"
        assert record.protocol == "jsonrpc"
        assert replay == (record,)
        assert _Handler.seen_payloads[-1]["method"] == "safe.rpc"
    finally:
        server.shutdown()
        server.server_close()


def test_tool_gateway_redacts_recorded_payloads(tmp_path: Path) -> None:
    server, url = _server()
    try:
        config = _config(tmp_path, url)

        record = proxy_http_tool(
            tmp_path,
            config,
            tool_name="safe.echo",
            payload={"token": "ghp_abcdefghijklmnopqrstuvwxyz123456"},
            session_id="gateway-redact",
        )

        assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in record.request_json
        assert "[REDACTED:" in record.request_json
        raw_log = (tmp_path / ".codetrials" / "tool-gateway" / "gateway-redact.jsonl").read_text(
            encoding="utf-8"
        )
        assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in raw_log
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(autouse=True)
def local_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    # All HTTP fixtures below use the in-process echo server.
    def local_address(_host: str, _port: int) -> str:
        return "127.0.0.1"

    monkeypatch.setattr("codetrials.runtime.tool_gateway._public_address", local_address)


def _config(tmp_path: Path, url: str):
    path = tmp_path / "tools.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "tools": [
                    {"name": "safe.echo", "protocol": "http", "url": url},
                    {"name": "safe.rpc", "protocol": "jsonrpc", "url": url},
                    {"name": "danger.delete", "protocol": "http", "url": url},
                ],
                "policy": {
                    "default": "block",
                    "allow": ["safe.echo", "safe.rpc"],
                    "block": ["danger.delete"],
                },
            }
        ),
        encoding="utf-8",
    )
    return load_tool_gateway_config(path)


def _server() -> tuple[ThreadingHTTPServer, str]:
    _Handler.seen_payloads = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = cast("tuple[str, int]", server.server_address)
    return server, f"http://{host}:{port}/tool"
