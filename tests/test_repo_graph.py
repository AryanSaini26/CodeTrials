from __future__ import annotations

from pathlib import Path

from codetrials.graph import (
    build_graph,
    file_criticality,
    graph_risk,
    load_graph,
    query_graph,
    save_graph,
)


def _repo(tmp_path: Path) -> Path:
    (tmp_path / "src" / "auth").mkdir(parents=True)
    (tmp_path / "src" / "auth" / "session.py").write_text("def login(): ...", encoding="utf-8")
    (tmp_path / "src" / "payments").mkdir(parents=True)
    (tmp_path / "src" / "payments" / "charge.py").write_text("def charge(): ...", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_session.py").write_text("def test_x(): ...", encoding="utf-8")
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("on: push", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        'dependencies = [\n  "typer>=0.12",\n  "pydantic>=2",\n]\n', encoding="utf-8"
    )
    return tmp_path


def test_build_graph_has_nodes(tmp_path: Path) -> None:
    graph = build_graph(_repo(tmp_path))
    files = {str(n.attributes["path"]) for n in graph.nodes_of("file")}
    assert "src/auth/session.py" in files
    assert any(n.kind == "test" for n in graph.nodes)
    deps = {str(n.attributes["name"]) for n in graph.nodes_of("dependency")}
    assert "typer" in deps and "pydantic" in deps


def test_tested_by_edge(tmp_path: Path) -> None:
    graph = build_graph(_repo(tmp_path))
    assert graph.has_relation("file:src/auth/session.py", "tested_by")
    assert not graph.has_relation("file:src/payments/charge.py", "tested_by")


def test_criticality_payments_highest(tmp_path: Path) -> None:
    graph = build_graph(_repo(tmp_path))
    pay = file_criticality(graph, "src/payments/charge.py")
    auth = file_criticality(graph, "src/auth/session.py")
    assert pay >= auth
    assert pay > 0.7


def test_query_files_without_tests(tmp_path: Path) -> None:
    graph = build_graph(_repo(tmp_path))
    results = query_graph(graph, "show payments files without tests")
    paths = {str(n.attributes["path"]) for n in results}
    assert "src/payments/charge.py" in paths
    assert "src/auth/session.py" not in paths


def test_graph_risk_orders_by_criticality(tmp_path: Path) -> None:
    rows = graph_risk(build_graph(_repo(tmp_path)))
    criticalities = [r.criticality for r in rows]
    assert criticalities == sorted(criticalities, reverse=True)


def test_save_and_load(tmp_path: Path) -> None:
    graph = build_graph(_repo(tmp_path))
    path = save_graph(graph, tmp_path / "g.json")
    reloaded = load_graph(path)
    assert len(reloaded.nodes) == len(graph.nodes)
    assert len(reloaded.edges) == len(graph.edges)
