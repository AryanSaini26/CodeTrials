"""Run one trusted, standalone assertion in a fresh process. No test discovery fallback."""

import ast
import builtins
import inspect
import json
import runpy
import sys
from pathlib import Path
from types import FrameType
from typing import Any

hit = False
asserted = False


def record(value: object) -> object:
    global hit
    hit = True
    return value


def trace(frame: FrameType, event: str, arg: object) -> Any:
    global asserted
    if event == "line" and frame.f_code.co_filename == "case.py" and frame.f_lineno in lines:
        asserted = True
    return trace


if __name__ == "__main__":
    sys.path.insert(0, str(Path.cwd()))
    builtins.__dict__["_ct_record"] = record
    source = Path("case.py").read_text(encoding="utf-8")
    lines = {n.lineno for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Assert)}
    namespace = runpy.run_path("case.py")
    (test,) = [
        value
        for key, value in namespace.items()
        if key.startswith("test_") and inspect.isfunction(value)
    ]
    outcome = "inconclusive"
    sys.settrace(trace)
    try:
        if test() is None and asserted:
            outcome = "pass"
    except AssertionError as exc:
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        if tb and tb.tb_frame.f_code.co_filename == "case.py" and tb.tb_lineno in lines:
            outcome = "fail"
    finally:
        sys.settrace(None)
    Path("observation.json").write_text(json.dumps([outcome, hit]), encoding="utf-8")
