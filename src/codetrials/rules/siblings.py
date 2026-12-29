"""Suggest related Python operations without importing a checkout or calling external services."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from codetrials.rollback.protocol import read


@dataclass(frozen=True)
class Operation:
    name: str
    path: str
    line: int
    tokens: frozenset[str]


def words(value: str) -> set[str]:
    return {x.lower() for x in re.findall(r"[A-Z]+(?=[A-Z][a-z]|\b)|[A-Z]?[a-z]+", value)}


def operations(path: Path) -> list[Operation]:
    tree = ast.parse(read(path))
    out: list[Operation] = []

    def scan(nodes: list[ast.stmt], scope: str = "") -> None:
        for node in nodes:
            if isinstance(node, ast.ClassDef):
                scan(node.body, f"{scope}{node.name}.")
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            name = f"{scope}{node.name}"
            features = {f"name.{part}" for part in words(name)}
            for arg in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
                if arg.arg not in ("self", "cls"):
                    features.add(f"param.{arg.arg}")
            for inner in ast.walk(node):
                if isinstance(inner, ast.Call):
                    if isinstance(inner.func, ast.Attribute):
                        features.add(f"call.{inner.func.attr}")
                    elif isinstance(inner.func, ast.Name):
                        features.add(f"call.{inner.func.id}")
            out.append(Operation(name, str(path), node.lineno, frozenset(features)))

    scan(tree.body)
    return out


def rank(source: Operation, others: list[Operation]) -> list[tuple[Operation, float, list[str]]]:
    ranked: list[tuple[Operation, float, list[str]]] = []
    for target in others:
        if target == source:
            continue
        shared = source.tokens & target.tokens
        if shared:
            score = len(shared) / len(source.tokens | target.tokens)
            ranked.append((target, score, sorted(shared)))
    return sorted(ranked, key=lambda t: (-t[1], t[0].path, t[0].line))


def main(args: list[str]) -> None:
    p = argparse.ArgumentParser(
        prog="codetrials rule-siblings",
        description="Rank possible siblings by shared Python names, parameters and calls.",
    )
    p.add_argument("file", type=Path)
    p.add_argument("operation", help="Function name, including any class prefix")
    p.add_argument("candidates", nargs="*", type=Path, help="Other Python files to inspect")
    opt = p.parse_args(args)
    paths = list(dict.fromkeys([opt.file, *opt.candidates]))
    if len(paths) > 64:
        p.error("Inspect at most 64 files")
    try:
        source_ops = operations(paths[0])
        matches = [f for f in source_ops if f.name == opt.operation]
        if len(matches) != 1:
            p.error("Expected exactly one source definition")
        others = source_ops + [f for path in paths[1:] for f in operations(path)]
    except (OSError, ValueError, SyntaxError, RecursionError):
        p.error("Expected readable Python files up to 256 KiB")
    output = [
        {
            "file": op.path,
            "operation": op.name,
            "line": op.line,
            "score": round(score, 4),
            "shared": shared,
        }
        for op, score, shared in rank(matches[0], others)[:12]
    ]
    print(json.dumps(output), file=sys.stdout)
