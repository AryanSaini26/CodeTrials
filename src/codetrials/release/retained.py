"""Replay captured outputs against clients that keep their previous tools/list."""

import importlib.metadata as metadata
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any, cast

import anyio
from mcp import ClientSession, types
from mcp.server.lowlevel import Server
from mcp.shared.memory import create_client_server_memory_streams

from .check import InputProblem, load
from .planner import Contract
from .session import Object


def _require(ok: bool) -> None:
    if not ok:
        raise InputProblem("Expected matching tool names and successful text replies")


def _object(value: Any) -> Object:
    _require(isinstance(value, dict))
    return cast(Object, value)


def _check_numbers(value: Any, depth: int = 0) -> None:
    # Keep the browser and CLI on the same lossless JSON subset.
    if depth > 48:
        raise InputProblem("Capture exceeds 48 levels")
    if isinstance(value, dict):
        for child in _object(value).values():
            _check_numbers(child, depth + 1)
    elif isinstance(value, list):
        for child in cast(list[Any], value):
            _check_numbers(child, depth + 1)
    elif isinstance(value, float) or (isinstance(value, int) and abs(value) >= 2**53):
        raise InputProblem("Use safe integers in captures")


@dataclass
class Capture:
    name: str
    schema: Object | None
    payload: Object | None

    @classmethod
    def read(cls, data: Any) -> "Capture":
        raw = _object(data)
        _require(set(raw) == {"tool", "reply"})
        tool, reply = _object(raw["tool"]), _object(raw["reply"])
        name = tool.get("name")
        if not isinstance(name, str) or not name:
            raise InputProblem("Missing tool name")
        _require(_object(tool.get("inputSchema")).get("type") == "object")
        schema = Contract.read(tool["outputSchema"]).schema if "outputSchema" in tool else None
        _require(reply.get("isError", False) is False)
        _require(isinstance(reply.get("content"), list))
        for item in reply["content"]:
            block = _object(item)
            _require(block.get("type") == "text" and isinstance(block.get("text"), str))
        payload = _object(reply["structuredContent"]) if "structuredContent" in reply else None
        return cls(name, schema, payload)


async def _call(client: ClientSession, serving: Capture) -> str:
    try:
        result = await client.call_tool("probe", {})
    except RuntimeError as exc:
        if "has an output schema but did not return structured content" in str(exc):
            return "missing_structured"
        if "Invalid structured content returned" in str(exc):
            return "wrong_shape"
        raise
    if result.isError or result.structuredContent != serving.payload:
        raise RuntimeError("Unexpected SDK response")
    return "accepted"


async def _replay(cached: Capture, serving: Capture) -> tuple[str, str]:
    """A real initialized client, a catalog switch, then a same-session relist."""
    server: Server[Any, Any] = Server("retained")
    generation = cached

    async def tools() -> list[types.Tool]:
        return [
            types.Tool(name="probe", inputSchema={"type": "object"}, outputSchema=generation.schema)
        ]

    async def run(name: str, arguments: Object) -> types.CallToolResult:
        # Pass through even a defective success response so the client evaluates it.
        # The fixture's name, text, metadata and input schema never enter the server.
        return types.CallToolResult(
            content=[types.TextContent(type="text", text="[omitted]")],
            structuredContent=generation.payload,
        )

    server.list_tools()(tools)
    server.call_tool()(run)
    retained = refreshed = None
    async with (
        create_client_server_memory_streams() as ((cr, cw), (sr, sw)),
        anyio.create_task_group() as tg,
    ):
        tg.start_soon(server.run, sr, sw, server.create_initialization_options())
        async with ClientSession(cr, cw) as client:
            await client.initialize()
            await client.list_tools()
            generation = serving
            retained = await _call(client, serving)
            await client.list_tools()
            refreshed = await _call(client, serving)
        tg.cancel_scope.cancel()
    if retained is None or refreshed is None:
        raise RuntimeError("Incomplete SDK session")
    return retained, refreshed


def _refresh_plan(rows: list[Object], route: list[str]) -> Object:
    """Try the four possible refresh schedules at most, preferring earlier ties."""
    checks = {(r["cached"], r["serving"]): r["retained"] for r in rows}
    broken = [stage for stage in route if checks[stage, stage] != "accepted"]
    if broken:
        return {"route": route, "refresh_before": None, "fix_first": broken}
    for count in range(len(route)):
        for refresh in combinations(route[1:], count):
            cached = route[0]
            for stage in route[1:]:
                if stage in refresh:
                    cached = stage
                if checks[cached, stage] != "accepted":
                    break
            else:
                return {"route": route, "refresh_before": list(refresh), "fix_first": []}
    raise RuntimeError("A full refresh must agree with the fresh checks")


async def _matrix(stages: dict[str, Capture], adjacent_only: bool) -> Object:
    rows: list[Object] = []
    with anyio.fail_after(15):
        for i, (cached, start) in enumerate(stages.items()):
            for j, (serving, end) in enumerate(stages.items()):
                before, after = await _replay(start, end)
                rows.append(
                    {
                        "cached": cached,
                        "serving": serving,
                        "retained": before,
                        "refreshed": after,
                        "in_scope": not adjacent_only or abs(i - j) <= 1,
                    }
                )
    # A client that relisted must agree with an independent fresh session.
    fresh = {r["serving"]: r["retained"] for r in rows if r["cached"] == r["serving"]}
    if any(row["refreshed"] != fresh[row["serving"]] for row in rows):
        raise RuntimeError("Unexpected cache state after refresh")
    rejected = [r for r in rows if r["retained"] != "accepted"]
    return {
        "sdk": metadata.version("mcp"),
        "scope": "adjacent_only" if adjacent_only else "all_sessions",
        "verdict": "block" if any(r["in_scope"] for r in rejected) else "pass",
        "fresh_failures": sum(value != "accepted" for value in fresh.values()),
        "excluded_failures": sum(not r["in_scope"] for r in rejected),
        "refresh_plans": {
            "rollback": _refresh_plan(rows, list(stages)),
            "recovery": _refresh_plan(rows, list(reversed(stages))),
        },
        "sessions": rows,
    }


def inspect_history(path: Path, adjacent_only: bool) -> Object:
    data = load(path)
    _check_numbers(data)
    order = ["current", "rollback"]
    if "bridge" in data:
        order.insert(1, "bridge")
    elif adjacent_only:
        raise InputProblem("--adjacent-only requires a bridge capture")
    if set(data) != set(order):
        raise InputProblem("Provide current and rollback captures with an optional bridge")
    stages = {key: Capture.read(data[key]) for key in order}
    if len({s.name for s in stages.values()}) != 1:
        raise InputProblem("Compare the same tool across all stages")
    return anyio.run(_matrix, stages, adjacent_only)
