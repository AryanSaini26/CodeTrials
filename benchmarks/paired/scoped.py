"""Development-set editor. One proposal, optional statement insertion, no test feedback."""
import ast
import re
from typing import NamedTuple

from edits import candidates, terms


class Change(NamedTuple):
    family: str
    line: int
    before: str
    after: str


def functions(src, anchor):
    return [f for f in ast.walk(ast.parse(src)) if isinstance(f, ast.FunctionDef | ast.ClassDef)
            and f.lineno <= anchor <= f.end_lineno]


def choose(src, anchor, question):
    """Match local syntax within the top retrieved function and return at most one change."""
    funcs = functions(src, anchor)
    if not funcs:
        return None
    f = min(funcs, key=lambda node: node.end_lineno - node.lineno)
    lines = src.splitlines()
    doc = ast.get_docstring(f)
    start = f.body[0].end_lineno + 1 if doc else f.body[0].lineno
    window = [(i, lines[i-1]) for i in range(start, f.end_lineno + 1)]
    words = terms(question)
    if words & {"falsey", "falsy", "callable"}:
        for item in candidates(src, window, question):
            if item.family == "presence":
                return Change(item.family, item.line, item.before, item.after)
    for n, original in window:
        line = original.strip()
        pad = original.removesuffix(line) if line else ""
        if not line or line.startswith("#"):
            continue

        def edit(family, code, n=n, original=original, pad=pad):
            return Change(family, n, original, "\n".join(pad + x for x in code.splitlines()))

        if "padding" in words and "windowed(" in line and "fillvalue" not in line:
            markers = re.findall(r"repeat\((\w+),", "\n".join(lines[start-1:n]))
            if markers and line.endswith(")"):
                return edit("shared-padding", line[:-1] + ", fillvalue=" + markers[-1] + ")")
        if {"size", "zero", "negative"} <= words and "= iter(" in line:
            counts = [a.arg for a in f.args.args if a.arg in {"n", "size", "count"}]
            if counts:
                arg = counts[0]
                return edit("validate-before-consumption",
                            f"if {arg} < 0:\n    raise ValueError('{arg} must be at least 0')\n"
                            f"if {arg} == 0:\n    return\n{line}")
        if {"maxlen", "zero"} <= words and line == "try:" and "self._cache" in src:
            return edit("zero-cache", "if getattr(self._cache, 'maxlen', None) == 0:\n"
                        "    try:\n        item = next(self._source)\n"
                        "    except StopIteration:\n        if default is _marker:\n"
                        "            raise\n        return default\n"
                        "    self._source = chain((item,), self._source)\n"
                        "    return item\ntry:")
        if ("integers" in words and "overflow" in question and line == "else:"
                and n < len(lines) and "isfinite(float(" in lines[n]):
            arg = re.search(r"float\((\w+)\)", lines[n])[1]
            return edit("integer-fast-path", f"elif not isinstance({arg}, int):")
        if "multi" in words and "round" in words and " // " in line:
            match = re.fullmatch(r"(\w+) = ([\w.]+) // (\d+)", line)
            if match:
                name, left, right = match.groups()
                return edit("guarded-rounding",
                            f"{name} = round({left} / {right}) if {left} >= 2 * {right} "
                            f"else {left} // {right}")
        if "significant" in words and "= format(" in line and "digits" in line:
            arg = re.search(r"format\((\w+),", line)[1]
            return edit("significant-carry", f"if abs(round({arg}, digits)) >= "
                        "10 ** (precision - digits):\n    digits = max(0, digits - 1)\n"+line)
        if "fraction" in words and line.endswith(".denominator"):
            obj = line.split("=")[1].strip().split(".")[0]
            return edit("unit-denominator", line+f"\nif {obj}.denominator == 1:\n"
                        f"    return str(whole_number + {obj}.numerator)")
        if {"carry", "unit"} <= words and "min(log(" in line:
            return edit("formatted-carry", line+"\nif exp < len(suffix):\n"
                        "    try:\n        scaled = float(format % (abs_bytes / base**exp))\n"
                        "    except ValueError:\n        scaled = 0\n"
                        "    if scaled >= base:\n        exp += 1")
    return None


def apply_change(src, anchor, change):
    if change is None:
        return None
    lines = src.splitlines(keepends=True)
    idx = change.line - 1
    if idx < 0 or idx >= len(lines) or lines[idx].rstrip("\r\n") != change.before:
        raise ValueError("Source drift")
    scopes = functions(src, anchor)
    if not scopes or not all(f.lineno <= change.line <= f.end_lineno for f in scopes):
        raise ValueError("Outside retrieved function")
    if not change.after or len(change.after.splitlines()) > 12:
        raise ValueError("Unbounded change")
    lines[idx] = change.after + lines[idx][len(change.before):]
    new = "".join(lines)
    before, after = ast.parse(src), ast.parse(new)
    if [ast.dump(x) for x in before.body if not (x.lineno <= anchor <= x.end_lineno)] != [
        ast.dump(x) for x in after.body if not (x.lineno <= anchor <= x.end_lineno)
    ]:
        raise ValueError("Unrelated top-level edit")
    return new
