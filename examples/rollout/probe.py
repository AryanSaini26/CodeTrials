"""Run controlled MCP client sessions in memory. Install the SDK in an isolated env first."""

import argparse
import importlib.metadata as meta
import itertools
import json
import sys
from pathlib import Path

import anyio
from jsonschema import SchemaError, ValidationError, validate
from mcp import ClientSession, types
from mcp.server.lowlevel import NotificationOptions, Server
from mcp.shared.memory import create_client_server_memory_streams

v1 = {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
v2 = {
    "type": "object",
    "properties": {"id": {"type": "integer"}, "status": {"type": "string"}},
    "required": ["id", "status"],
}
schemas = dict(
    stable=v1,
    optional={**v2, "required": ["id"]},
    required=v2,
    rename={
        "type": "object",
        "properties": {"job_id": {"type": "integer"}},
        "required": ["job_id"],
    },
)
payloads = dict(
    stable={"id": 41},
    optional={"id": 41, "status": "queued"},
    required={"id": 41, "status": "queued"},
    rename={"job_id": 41},
)


def accepts(obj, schema):
    try:
        validate(obj, schema)
        return True
    except ValidationError:
        return False


async def case(scenario, shape, schemas, payloads):
    s = Server("queue-fixture")
    delivered = anyio.Event()
    announced = anyio.Event()
    release = anyio.Event()
    old = "stable"
    new = shape
    generation = [new if scenario == "fresh_new" else old]
    trace = []
    states = []

    @s.list_tools()
    async def tools():
        trace.append("tools/list=" + generation[0])
        return [
            types.Tool(
                name="queue_report",
                inputSchema={"type": "object", "properties": {}},
                outputSchema=schemas[generation[0]],
            )
        ]

    @s.call_tool()
    async def run(name, arguments):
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

    async def notice(message):
        if isinstance(message, types.ServerNotification) and isinstance(
            message.root, types.ToolListChangedNotification
        ):
            trace.append("list_changed received")
            announced.set()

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
            if not init.capabilities.tools.listChanged:
                raise RuntimeError("No change notifications")
            await client.list_tools()
            out = []

            async def call():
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
        "protocol": init.protocolVersion,
        "generation": states,
        "trace": trace,
        "outcome": out[0],
        "new_accepted_by_old": accepts(payloads[new], schemas[old]),
        "old_accepted_by_new": accepts(payloads[old], schemas[new]),
    }


def check_local(data):
    if isinstance(data, dict):
        if data.keys() & {"$ref", "$recursiveRef", "$dynamicRef", "$schema", "$id"}:
            raise ValueError("Use a self-contained schema without reference or dialect keywords")
        for value in data.values():
            check_local(value)
    elif isinstance(data, list):
        for value in data:
            check_local(value)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Repeated JSON key")
        result[key] = value
    return result


def load_fixture(path):
    with path.open("rb") as source:
        raw = source.read(65537)
    if len(raw) > 65536:
        raise ValueError("Fixture exceeds 64 KiB")
    data = json.loads(raw, object_pairs_hook=unique)
    json.dumps(data, allow_nan=False)
    if not isinstance(data, dict) or set(data) != {"old", "new"}:
        raise ValueError("Supply old and new")
    catalogs = {}
    samples = {}
    for key, tag in (("old", "stable"), ("new", "custom")):
        item = data[key]
        if not isinstance(item, dict) or set(item) != {"schema", "reply"}:
            raise ValueError("Each version needs a schema and a reply")
        schema, reply = item["schema"], item["reply"]
        if (
            not isinstance(schema, dict)
            or schema.get("type") != "object"
            or not isinstance(reply, dict)
        ):
            raise ValueError("Use object schemas and object replies")
        check_local(schema)
        if not accepts(reply, schema):
            raise ValueError(f"The {key} fixture does not match its own schema")
        catalogs[tag] = schema
        samples[tag] = reply
    return catalogs, samples


SCENARIOS = ("fresh_old", "fresh_new", "relist_before", "pending_wait", "pending_refresh")


async def main(args):
    catalogs, samples = load_fixture(args.fixture) if args.fixture else (schemas, payloads)
    shapes = ["custom"] if args.fixture else catalogs
    failed = False
    for shape, scenario, iteration in itertools.product(shapes, SCENARIOS, range(1, args.runs + 1)):
        with anyio.fail_after(15):
            res = await case(scenario, shape, catalogs, samples)
        if res["outcome"] != "accepted":
            failed = True
        print(json.dumps(dict(repeat=iteration, **res)), flush=True)
    return int(failed and args.fail_on_rejection)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--fixture", type=Path, help="Two trusted, synthetic tool versions")
    parser.add_argument("--fail-on-rejection", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.runs <= 50:
        parser.error("Use 1 to 50 runs")
    try:
        sys.exit(anyio.run(main, args))
    except SchemaError:
        parser.error("Use a valid self-contained JSON Schema for each version")
    except RecursionError:
        parser.error("The sample is nested too deeply")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
