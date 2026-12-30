"""Recreate the three local FastMCP exports used in the retained-session demo."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import anyio
from mcp import types
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session

RELEASES = {"current": "1.10.0", "bridge": "1.30.0", "rollback": "1.9.4"}


def typed() -> FastMCP:
    app = FastMCP("typed")

    @app.tool()
    def lookup() -> int:
        return 16

    return app


def staged() -> FastMCP:
    app = FastMCP("staged")

    @app.tool()
    def lookup() -> types.CallToolResult:
        return types.CallToolResult(
            content=[types.TextContent(type="text", text="16")],
            structuredContent={"result": 16},
        )

    return app


async def capture(app: FastMCP) -> dict[str, Any]:
    # The same protocol calls work against your own local, side-effect-free test app.
    async with create_connected_server_and_client_session(app._mcp_server) as client:
        (tool,) = (await client.list_tools()).tools
        reply = await client.call_tool(tool.name, {})
        return {
            "tool": tool.model_dump(mode="json", by_alias=True, exclude_none=True),
            "reply": reply.model_dump(mode="json", by_alias=True, exclude_none=True),
        }


def record() -> dict[str, Any]:
    captures = {}
    for name, version in RELEASES.items():
        output = subprocess.check_output(
            [
                "uv",
                "run",
                "--no-project",
                "--isolated",
                "--python",
                "3.12",
                "--with",
                f"mcp=={version}",
                "--with",
                "pydantic==2.12.5",
                str(Path(__file__).resolve()),
                name,
            ]
        )
        captures[name] = json.loads(output)
    return captures


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(record(), indent=2))
    else:
        print(json.dumps(anyio.run(capture, staged() if sys.argv[1] == "bridge" else typed())))
