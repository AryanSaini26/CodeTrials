"""Move an actual pending approval from one local SDK worker to another."""

import ast
import asyncio
import json
from importlib.metadata import version
from pathlib import Path

from agents import Agent, RunConfig, Runner, RunState
from agents.exceptions import UserError
from agents.mcp.util import MCPUtil
from jsonschema import Draft202012Validator
from strict_sdk import ReportServer, Script, definition

STRICT = {"0.28.0": False, "0.29.0": True}[version("openai-agents")]
CONFIG = RunConfig(tracing_disabled=True)


class OfflineResume(Script):
    async def get_response(self, *args, **kwargs):
        raise RuntimeError("Resume unexpectedly needed a fresh completion")


def build(args=None, *, strict=STRICT):
    tool = definition(True)
    server = ReportServer(tool)
    converted = MCPUtil.to_function_tool(tool, server, convert_schemas_to_strict=strict)
    if converted.strict_json_schema != strict:
        raise RuntimeError("Unexpected conversion mode")
    if args is not None:
        wire = {"first": None, "last": None, **args} if strict else args
        Draft202012Validator(converted.params_json_schema).validate(wire)
        model = Script(tool.name, wire)
    else:
        model = OfflineResume(tool.name, {})
    agent = Agent(
        name="reader", model=model, tools=[converted], tool_use_behavior="stop_on_first_tool"
    )
    return agent, server


def prepare(args, *, strict=STRICT):
    agent, server = build(args, strict=strict)
    pending = asyncio.run(Runner.run(agent, "Preview", run_config=CONFIG))
    (request,) = pending.interruptions
    if server.seen or json.loads(request.arguments) != args:
        raise RuntimeError("Unexpected argument at approval time")
    return pending.to_state().to_json()


async def resume(path, strict):
    agent, server = build(strict=strict)
    try:
        state = await RunState.from_json(agent, json.loads(path.read_text(encoding="utf-8")))
    except UserError as error:
        # An explicit version refusal is a result. Unexpected exceptions remain inconclusive.
        if str(error).startswith("Run state schema version is not supported."):
            return None
        raise
    (request,) = state.get_interruptions()
    reviewed = json.loads(request.arguments)
    state.approve(request)
    result = await Runner.run(agent, state, run_config=CONFIG)
    return {
        "reviewed": reviewed,
        "received": server.seen,
        "outcome": json.loads(ast.literal_eval(result.final_output)["text"]),
    }


def observe(saved, *, strict=STRICT):
    path = Path("approval.json")
    path.write_text(json.dumps(saved), encoding="utf-8")
    return asyncio.run(resume(path, strict))
