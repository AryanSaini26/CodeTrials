"""Local persistence for context units and graphs (under ``.codetrials/context``)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.context_firewall.model import (
    ContextEdge,
    ContextNode,
    ContextProvenanceGraph,
    ContextUnit,
)


def context_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "context"


def _units_path(repo_root: Path, session_id: str) -> Path:
    return context_dir(repo_root) / "units" / f"{session_id}.json"


def _latest_path(repo_root: Path) -> Path:
    return context_dir(repo_root) / "latest.json"


def save_units(repo_root: Path, session_id: str, units: list[ContextUnit]) -> Path:
    path = _units_path(repo_root, session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps([u.to_dict() for u in units], indent=2) + "\n", encoding="utf-8"
    )
    _latest_path(repo_root).parent.mkdir(parents=True, exist_ok=True)
    _latest_path(repo_root).write_text(
        json.dumps({"session_id": session_id}) + "\n", encoding="utf-8"
    )
    return path


def _unit_from_dict(item: dict[str, object]) -> ContextUnit:
    return ContextUnit(
        context_id=str(item["context_id"]), session_id=str(item["session_id"]),
        source_type=str(item["source_type"]), trust_level=str(item["trust_level"]),
        context_class=str(item["context_class"]), content_hash=str(item["content_hash"]),
        redacted_summary=str(item["redacted_summary"]), created_at=str(item["created_at"]),
        sensitive=bool(item.get("sensitive", False)),
        public_safe=bool(item.get("public_safe", True)),
        metadata=cast("dict[str, str]", item.get("metadata", {})),
    )


def load_units(repo_root: Path, session_id: str) -> list[ContextUnit]:
    path = _units_path(repo_root, session_id)
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [_unit_from_dict(item) for item in raw]


def latest_session_id(repo_root: Path) -> str | None:
    path = _latest_path(repo_root)
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    session = raw.get("session_id")
    return str(session) if session else None


def load_latest_units(repo_root: Path) -> list[ContextUnit]:
    session_id = latest_session_id(repo_root)
    if session_id is None:
        return []
    return load_units(repo_root, session_id)


def get_unit(repo_root: Path, context_id: str) -> ContextUnit | None:
    units_dir = context_dir(repo_root) / "units"
    if not units_dir.is_dir():
        return None
    for path in sorted(units_dir.glob("*.json")):
        raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
        for item in raw:
            if str(item.get("context_id")) == context_id:
                return _unit_from_dict(item)
    return None


def save_graph(repo_root: Path, graph: ContextProvenanceGraph) -> Path:
    path = context_dir(repo_root) / "graphs" / f"{graph.session_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(graph.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def load_graph(repo_root: Path, session_id: str) -> ContextProvenanceGraph | None:
    path = context_dir(repo_root) / "graphs" / f"{session_id}.json"
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    nodes = tuple(
        ContextNode(node_id=str(n["node_id"]), node_type=str(n["node_type"]),
                    label=str(n["label"]))
        for n in cast("list[dict[str, object]]", raw.get("nodes", []))
    )
    edges = tuple(
        ContextEdge(from_id=str(e["from_id"]), to_id=str(e["to_id"]),
                    edge_type=str(e["edge_type"]))
        for e in cast("list[dict[str, object]]", raw.get("edges", []))
    )
    return ContextProvenanceGraph(
        graph_id=str(raw["graph_id"]), session_id=str(raw["session_id"]),
        nodes=nodes, edges=edges,
    )
