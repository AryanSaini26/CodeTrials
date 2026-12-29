"""One isolated session, shared by the field probe and installed release check."""

import importlib.metadata as meta
import sys
from typing import Any

import anyio
from jsonschema import ValidationError, validate
from mcp import ClientSession, types
from mcp.server.lowlevel import NotificationOptions, Server
from mcp.shared.memory import create_client_server_memory_streams

SCENARIOS = ("fresh_old", "fresh_new", "relist_before", "pending_wait", "pending_refresh")
type Object = dict[str, Any]


def accepts(obj: Object, schema: Object) -> bool:
    try:
        validate(obj, schema)
        return True
    except ValidationError:
        return False


async def case(
    scenario: str, shape: str, schemas: dict[str, Object], payloads: dict[str, Object]
) -> Object:
    s: Server[Any, Any] = Server("queue-fixture")
    delivered = anyio.Event()
    announced = anyio.Event()
    release = anyio.Event()
    old = "stable"
    new = shape
    generation = [new if scenario == "fresh_new" else old]
    trace: list[str] = []
    states: list[str] = []

    async def tools() -> list[types.Tool]:
        trace.append("tools/list=" + generation[0])
        return [
            types.Tool(
                name="queue_report",
                inputSchema={"type": "object", "properties": {}},
                outputSchema=schemas[generation[0]],
            )
        ]

    async def run(name: str, arguments: Object) -> Object:
        at_start = generation[0]
        states.append(at_start)
        trace.append("queued=" + at_start)
        delivered.set()
        if scenario.startswith("pending_"):
            generation[0] = new
            await s.request_context.session.send_tool_list_changed()
            await release.wait()
        trace.append("return=" + at_start)
        return payloads[at_start]

    async def notice(message: object) -> None:
        if isinstance(message, types.ServerNotification) and isinstance(
            message.root, types.ToolListChangedNotification
        ):
            trace.append("list_changed received")
            announced.set()

    s.list_tools()(tools)
    s.call_tool()(run)
    out: list[str] = []
    protocol = ""
    async with (
        create_client_server_memory_streams() as ((cr, cw), (sr, sw)),
        anyio.create_task_group() as tg,
    ):
        tg.start_soon(
            s.run,
            sr,
            sw,
            s.create_initialization_options(NotificationOptions(tools_changed=True)),
        )
        async with ClientSession(cr, cw, message_handler=notice) as client:
            init = await client.initialize()
            if not init.capabilities.tools or not init.capabilities.tools.listChanged:
                raise RuntimeError("No change notifications")
            await client.list_tools()
            protocol = init.protocolVersion

            async def call() -> None:
                try:
                    result = await client.call_tool("queue_report", {})
                    out.append("tool_error" if result.isError else "accepted")
                    if not result.isError and result.structuredContent != payloads[states[-1]]:
                        raise RuntimeError("Response differs from fixture")
                except RuntimeError as exc:
                    if "Invalid structured content returned" not in str(exc):
                        raise
                    out.append("rejected")

            if scenario == "relist_before":
                generation[0] = new
                await client.list_tools()
            if scenario.startswith("pending_"):
                async with anyio.create_task_group() as pending:
                    pending.start_soon(call)
                    await delivered.wait()
                    await announced.wait()
                    if scenario == "pending_refresh":
                        await client.list_tools()
                    release.set()
                if scenario == "pending_wait":
                    await client.list_tools()
            else:
                await call()
            if len(out) != 1 or len(states) != 1:
                raise RuntimeError("Expected one effect and one outcome")
        tg.cancel_scope.cancel()
    return {
        "scenario": scenario,
        "shape": shape,
        "sdk": meta.version("mcp"),
        "py": sys.version.split()[0],
        "protocol": protocol,
        "generation": states,
        "trace": trace,
        "outcome": out[0],
        "new_accepted_by_old": accepts(payloads[new], schemas[old]),
        "old_accepted_by_new": accepts(payloads[old], schemas[new]),
    }
