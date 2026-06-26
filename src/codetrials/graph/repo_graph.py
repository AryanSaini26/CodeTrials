"""Build a repo risk knowledge graph from local sources.

Nodes: file, test, dependency, owner, finding. Edges: tested_by, owned_by,
depends_on, introduced_finding. The graph powers risk queries, file criticality,
and graph-aware risk scoring. Everything is derived locally; no code is uploaded.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

from codetrials.runtime.normalizer import categorize_path

_SKIP_DIRS = frozenset(
    {".git", ".venv", "venv", "node_modules", ".codetrials", "__pycache__", ".mypy_cache",
     ".pytest_cache", ".ruff_cache", "dist", "build", "site"}
)

# Higher = more sensitive. Drives criticality and risk.
_CATEGORY_CRITICALITY: dict[str, float] = {
    "ci": 0.9,
    "dependency": 0.7,
    "auth": 0.95,
    "payments": 1.0,
    "infra": 0.9,
    "test": 0.4,
    "source": 0.5,
    "docs": 0.1,
}

_SENSITIVE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "auth": ("auth", "login", "session", "token", "password"),
    "payments": ("payment", "billing", "invoice", "checkout", "stripe"),
    "infra": ("infra", "terraform", "kubernetes", "deploy", "helm"),
}


def _domain_for(path: str) -> str:
    lowered = path.lower()
    for domain, keywords in _SENSITIVE_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return domain
    return categorize_path(path)


def _empty_attrs() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class GraphNode:
    id: str
    kind: str  # file | test | dependency | owner | finding
    attributes: dict[str, object] = field(default_factory=_empty_attrs)


@dataclass(frozen=True, slots=True)
class GraphEdge:
    source: str
    target: str
    relation: str


@dataclass(frozen=True, slots=True)
class RepoGraph:
    nodes: tuple[GraphNode, ...]
    edges: tuple[GraphEdge, ...]

    def nodes_of(self, kind: str) -> tuple[GraphNode, ...]:
        return tuple(node for node in self.nodes if node.kind == kind)

    def has_relation(self, target: str, relation: str) -> bool:
        return any(e.target == target and e.relation == relation for e in self.edges)

    def edges_to(self, target: str, relation: str) -> tuple[GraphEdge, ...]:
        return tuple(e for e in self.edges if e.target == target and e.relation == relation)


def _iter_files(repo_root: Path) -> list[str]:
    files: list[str] = []
    for path in repo_root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        files.append(rel.as_posix())
    return sorted(files)


def _parse_dependencies(repo_root: Path) -> list[str]:
    pyproject = repo_root / "pyproject.toml"
    if not pyproject.is_file():
        return []
    deps: list[str] = []
    text = pyproject.read_text(encoding="utf-8")
    in_deps = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("dependencies") and "[" in stripped:
            in_deps = True
            continue
        if in_deps:
            if stripped.startswith("]"):
                in_deps = False
                continue
            match = re.search(r'"([A-Za-z0-9_.\-]+)', stripped)
            if match:
                deps.append(match.group(1))
    return sorted(set(deps))


def _parse_owners(repo_root: Path) -> dict[str, list[str]]:
    for candidate in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS"):
        path = repo_root / candidate
        if path.is_file():
            owners: dict[str, list[str]] = {}
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                parts = stripped.split()
                if len(parts) >= 2:
                    owners[parts[0]] = parts[1:]
            return owners
    return {}


def build_graph(repo_root: Path) -> RepoGraph:
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    files = _iter_files(repo_root)

    test_files = [f for f in files if categorize_path(f) == "test"]
    # Map a source file to a likely test by stem.
    test_stems = {Path(t).stem.replace("test_", "").replace("_test", ""): t for t in test_files}

    for rel in files:
        category = categorize_path(rel)
        domain = _domain_for(rel)
        kind = "test" if category == "test" else "file"
        nodes.append(
            GraphNode(
                id=f"file:{rel}",
                kind=kind,
                attributes={"path": rel, "category": category, "domain": domain},
            )
        )
        if kind == "file":
            stem = Path(rel).stem
            if stem in test_stems:
                edges.append(GraphEdge(f"file:{test_stems[stem]}", f"file:{rel}", "tested_by"))

    for dep in _parse_dependencies(repo_root):
        nodes.append(GraphNode(id=f"dep:{dep}", kind="dependency", attributes={"name": dep}))

    owners = _parse_owners(repo_root)
    for pattern, owner_list in owners.items():
        for owner in owner_list:
            owner_id = f"owner:{owner}"
            if not any(n.id == owner_id for n in nodes):
                nodes.append(GraphNode(id=owner_id, kind="owner", attributes={"name": owner}))
            edges.append(GraphEdge(owner_id, f"pattern:{pattern}", "owns"))

    _add_findings(repo_root, nodes, edges)
    return RepoGraph(nodes=tuple(nodes), edges=tuple(edges))


def _add_findings(repo_root: Path, nodes: list[GraphNode], edges: list[GraphEdge]) -> None:
    try:
        from codetrials.db import RunRepository

        history = RunRepository(repo_root)
        suites = history.list_suite_runs(50)
    except Exception:
        return
    seen: set[str] = set()
    for suite in suites:
        for run in history.list_agent_runs(suite.id):
            for finding in history.list_findings(run.id):
                if finding.file_path is None:
                    continue
                finding_id = f"finding:{finding.category}:{finding.file_path}"
                if finding_id not in seen:
                    seen.add(finding_id)
                    nodes.append(
                        GraphNode(
                            id=finding_id, kind="finding",
                            attributes={"category": finding.category, "severity": finding.severity},
                        )
                    )
                edges.append(
                    GraphEdge(finding_id, f"file:{finding.file_path}", "introduced_finding")
                )


def file_criticality(graph: RepoGraph, path: str) -> float:
    """Return a 0-1 criticality score for a file path."""
    node = next((n for n in graph.nodes if n.id == f"file:{path}"), None)
    if node is None:
        base = _CATEGORY_CRITICALITY.get(_domain_for(path), 0.5)
    else:
        domain = str(node.attributes.get("domain", ""))
        category = str(node.attributes.get("category", "source"))
        base = _CATEGORY_CRITICALITY.get(domain, _CATEGORY_CRITICALITY.get(category, 0.5))
    has_tests = graph.has_relation(f"file:{path}", "tested_by")
    findings = len(graph.edges_to(f"file:{path}", "introduced_finding"))
    score = base
    if not has_tests:
        score = min(1.0, score + 0.15)
    score = min(1.0, score + 0.1 * findings)
    return round(score, 4)


@dataclass(frozen=True, slots=True)
class RiskFile:
    path: str
    criticality: float
    has_tests: bool
    findings: int
    category: str


def graph_risk(graph: RepoGraph, *, limit: int = 25) -> tuple[RiskFile, ...]:
    rows: list[RiskFile] = []
    for node in graph.nodes_of("file"):
        path = str(node.attributes.get("path", ""))
        rows.append(
            RiskFile(
                path=path,
                criticality=file_criticality(graph, path),
                has_tests=graph.has_relation(node.id, "tested_by"),
                findings=len(graph.edges_to(node.id, "introduced_finding")),
                category=str(node.attributes.get("domain", node.attributes.get("category", ""))),
            )
        )
    rows.sort(key=lambda r: (-r.criticality, -r.findings, r.path))
    return tuple(rows[:limit])


def query_graph(graph: RepoGraph, query: str) -> tuple[GraphNode, ...]:
    """Answer a small set of canned, deterministic queries."""
    q = query.lower().strip()
    files = graph.nodes_of("file")

    def _domain(node: GraphNode) -> str:
        return str(node.attributes.get("domain", node.attributes.get("category", "")))

    if "without" in q and "test" in q:
        domain_filter = _query_domain(q)
        return tuple(
            n for n in files
            if not graph.has_relation(n.id, "tested_by")
            and (domain_filter is None or _domain(n) == domain_filter)
        )
    if "with findings" in q or ("finding" in q and "without" not in q):
        return tuple(n for n in files if graph.edges_to(n.id, "introduced_finding"))
    if "dependency" in q or "dependencies" in q:
        return graph.nodes_of("dependency")
    if "owner" in q:
        return graph.nodes_of("owner")
    domain_filter = _query_domain(q)
    if domain_filter is not None:
        return tuple(n for n in files if _domain(n) == domain_filter)
    return files


def _query_domain(query: str) -> str | None:
    for domain in ("auth", "payments", "ci", "infra", "test", "docs", "dependency"):
        if domain in query:
            return domain
    return None


def save_graph(graph: RepoGraph, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "nodes": [asdict(n) for n in graph.nodes],
        "edges": [asdict(e) for e in graph.edges],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_graph(path: Path) -> RepoGraph:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    node_dicts = [cast("dict[str, object]", n) for n in cast("list[object]", raw.get("nodes", []))]
    nodes = tuple(
        GraphNode(
            id=str(n["id"]),
            kind=str(n["kind"]),
            attributes=cast("dict[str, object]", n.get("attributes", {})),
        )
        for n in node_dicts
    )
    edge_dicts = [cast("dict[str, object]", e) for e in cast("list[object]", raw.get("edges", []))]
    edges = tuple(
        GraphEdge(source=str(e["source"]), target=str(e["target"]), relation=str(e["relation"]))
        for e in edge_dicts
    )
    return RepoGraph(nodes=nodes, edges=edges)
