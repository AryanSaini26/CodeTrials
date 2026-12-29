"""Check FastAPI-derived FastMCP tools against native tools. In-process only."""

import asyncio
from typing import Annotated, Literal

from fastapi import FastAPI
from fastmcp import Client, FastMCP
from jsonschema import Draft202012Validator
from pydantic import BaseModel, Field, ValidationError


class Email(BaseModel):
    kind: Literal["email"]
    inbox: str


class Desk(BaseModel):
    kind: Literal["desk"]
    room: str


class Selection(BaseModel):
    delivery: Annotated[Email | Desk, Field(discriminator="kind")]


def direct(args):
    try:
        return Selection.model_validate(args).model_dump()
    except ValidationError:
        return None


async def replay(args):
    app = FastAPI()
    calls = []

    @app.post("/preview", operation_id="preview")
    def preview(selection: Selection) -> dict:
        calls.append(selection.model_dump())
        return selection.model_dump()

    native = FastMCP("native")

    @native.tool
    def original(delivery: Annotated[Email | Desk, Field(discriminator="kind")]) -> dict:
        return Selection(delivery=delivery).model_dump()

    async with Client(native) as control:
        (tool,) = await control.list_tools()
        assert admits(tool, args) == (direct(args) is not None)

    async with Client(FastMCP.from_fastapi(app)) as client:
        (tool,) = await client.list_tools()
        if not admits(tool, args):
            return {"admitted": False}
        reply = await client.call_tool(tool.name, args, raise_on_error=False)
        return {
            "admitted": True,
            "calls": calls,
            "outcome": None if reply.is_error else reply.structured_content,
        }


def admits(tool, args):
    schema = tool.input_schema if hasattr(tool, "input_schema") else tool.inputSchema
    return Draft202012Validator(schema).is_valid(args)


def trace(args):
    return asyncio.run(replay(args))
