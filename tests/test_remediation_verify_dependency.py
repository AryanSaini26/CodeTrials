"""Tests for the dependency exploitability verifier (Phase 7). Fixtures only."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.verify_dependency import (
    dependency_risk_graph,
    explain_dependency,
    gather_dependency_facts,
    verify_dependency_finding,
)


def _dep(
    source: str = "npm_audit", package: str = "lodash", fixed: str | None = "4.17.21"
) -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_d", "source": source, "source_finding_id": "1",
        "category": "dependency", "severity": "critical", "confidence": "high",
        "file_category": "dependency", "path_hash": "abc", "line_bucket": "unknown",
        "public_safe_summary": "vuln dep", "created_at": "t",
        "package": package, "fixed_version": fixed,
    })
    assert isinstance(f, Finding)
    return f


def _npm_repo(tmp_path: Path, *, dev: bool = False) -> Path:
    section = "devDependencies" if dev else "dependencies"
    (tmp_path / "package.json").write_text(
        json.dumps({section: {"lodash": "^4.17.0"}}), encoding="utf-8"
    )
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    return tmp_path


def test_npm_direct_dependency_verified(tmp_path: Path) -> None:
    repo = _npm_repo(tmp_path)
    proof = verify_dependency_finding(_dep(), repo)
    assert proof.verification_status == "likely_exploitable"
    facts = gather_dependency_facts(repo, _dep())
    assert facts.declared and facts.dependency_type == "direct"
    assert facts.fixed_version_available


def test_npm_dev_dependency_classified(tmp_path: Path) -> None:
    repo = _npm_repo(tmp_path, dev=True)
    facts = gather_dependency_facts(repo, _dep())
    assert facts.dependency_type == "dev"


def test_pip_dependency_verified(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("jinja2==2.11.2\n", encoding="utf-8")
    proof = verify_dependency_finding(
        _dep(source="pip_audit", package="jinja2", fixed="2.11.3"), tmp_path
    )
    assert proof.verification_status == "likely_exploitable"


def test_package_not_declared_is_false_positive(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(json.dumps({"dependencies": {}}), encoding="utf-8")
    proof = verify_dependency_finding(_dep(), tmp_path)
    assert proof.verification_status == "false_positive_candidate"


def test_unsupported_ecosystem(tmp_path: Path) -> None:
    f = _dep(source="custom")
    proof = verify_dependency_finding(f, tmp_path)
    assert proof.verification_status == "unsupported"


def test_no_fixed_version_noted(tmp_path: Path) -> None:
    repo = _npm_repo(tmp_path)
    proof = verify_dependency_finding(_dep(fixed=None), repo)
    assert any("no fixed version" in lim for lim in proof.limitations)


def test_risk_graph_public_safe() -> None:
    graph = dependency_risk_graph([_dep()])
    assert graph["count"] == 1
    nodes = graph["nodes"]
    assert isinstance(nodes, list)
    assert nodes[0]["package"] == "lodash"  # public package name is allowed


def test_explain_readable(tmp_path: Path) -> None:
    text = explain_dependency(_npm_repo(tmp_path), _dep())
    assert "lodash" in text
    assert "direct" in text
