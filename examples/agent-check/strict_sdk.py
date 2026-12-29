"""Real Agents SDK, scripted model and an in-memory MCP server. No remote model."""

import ast
import asyncio
import json

from agents import Agent, Model, ModelResponse, RunConfig, Runner, RunState, Usage
from agents.mcp import MCPServer
from agents.mcp.util import MCPUtil
from jsonschema import Draft202012Validator
from mcp.types import CallToolResult, TextContent, Tool
from openai.types.responses import ResponseFunctionToolCall


# Separate tool definitions avoid overloading null to mean both "any" and
# "uncategorized". category has to be present on the filtered tool.
def definition(filtered):
    fields = {key: {"type": "integer", "minimum": 1} for key in ("first", "last")}
    if filtered:
        fields["category"] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    return Tool(
        name="filtered_report" if filtered else "report",
        description="Preview rows from a fictional report",
        inputSchema={
            "type": "object",
            "properties": fields,
            "required": ["category"] if filtered else [],
            "additionalProperties": False,
        },
    )


def direct(args):
    if "first" in args and "last" in args:
        return None
    rows = [
        i
        for i, cat in enumerate(["food", None, "travel", None], 1)
        if "category" not in args or args["category"] == cat
    ]
    if "last" in args:
        rows = rows[-args["last"] :]
    return {"rows": rows[: args.get("first")]}


class ReportServer(MCPServer):
    name = "local_report"

    def __init__(self, tool):
        super().__init__(require_approval="always")
        self.tool = tool
        self.seen = []

    async def list_tools(self, *args, **kwargs):
        return [self.tool]

    async def call_tool(self, tool_name, arguments=None, **kwargs):
        assert tool_name == self.tool.name
        self.seen.append(arguments)
        text = json.dumps(direct(arguments))
        return CallToolResult(content=[TextContent(type="text", text=text)])

    async def connect(self):
        pass

    async def cleanup(self):
        pass

    async def get_prompt(self, *args, **kwargs):
        raise NotImplementedError

    async def list_prompts(self, *args, **kwargs):
        raise NotImplementedError


class Script(Model):
    def __init__(self, name, args):
        self.name, self.args = name, args

    async def get_response(self, *args, **kwargs):
        call = ResponseFunctionToolCall(
            name=self.name,
            arguments=json.dumps(self.args),
            call_id="report_1",
            type="function_call",
        )
        return ModelResponse(output=[call], usage=Usage(), response_id=None)

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError


async def replay(args):
    tool = definition("category" in args)
    server = ReportServer(tool)
    converted = MCPUtil.to_function_tool(tool, server, convert_schemas_to_strict=True)
    if not converted.strict_json_schema:
        raise RuntimeError("SDK fell back to non-strict mode")
    wire = {"first": None, "last": None, **args}
    if not Draft202012Validator(converted.params_json_schema).is_valid(wire):
        return {"admitted": False}
    agent = Agent(
        name="reader",
        model=Script(tool.name, wire),
        tools=[converted],
        tool_use_behavior="stop_on_first_tool",
    )
    config = RunConfig(tracing_disabled=True)
    pending = await Runner.run(agent, "Preview", run_config=config)
    (request,) = pending.interruptions
    approved = json.loads(request.arguments)
    data = json.loads(json.dumps(pending.to_state().to_json()))
    restored = await RunState.from_json(agent, data)
    (review,) = restored.get_interruptions()
    restored_args = json.loads(review.arguments)
    restored.approve(review)
    result = await Runner.run(agent, restored, run_config=config)
    return {
        "admitted": True,
        "approved": approved,
        "restored": restored_args,
        "calls": server.seen,
        "outcome": json.loads(ast.literal_eval(result.final_output)["text"]),
    }


def trace(args):
    return asyncio.run(replay(args))
