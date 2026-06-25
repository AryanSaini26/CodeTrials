from __future__ import annotations

import json
from pathlib import Path

from codetrials.importers import (
    ImportsStore,
    parse_github_checks,
    parse_junit,
    parse_sarif,
    parse_semgrep,
    parse_snyk,
)


def test_parse_junit(tmp_path: Path) -> None:
    path = tmp_path / "results.xml"
    path.write_text(
        '<testsuite name="s" tests="2" failures="1">'
        '<testcase classname="a" name="ok"/>'
        '<testcase classname="b" name="bad"><failure message="boom"/></testcase>'
        "</testsuite>",
        encoding="utf-8",
    )
    findings = parse_junit(path)
    assert len(findings) == 1
    assert findings[0].source_tool == "junit"
    assert "boom" in findings[0].message


def test_parse_sarif(tmp_path: Path) -> None:
    path = tmp_path / "r.sarif"
    path.write_text(
        json.dumps(
            {
                "runs": [
                    {
                        "tool": {"driver": {"name": "Semgrep"}},
                        "results": [
                            {"ruleId": "x.y", "level": "error",
                             "message": {"text": "bad code"}}
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    findings = parse_sarif(path)
    assert findings[0].rule_id == "x.y"
    assert findings[0].source_tool == "Semgrep"


def test_parse_semgrep(tmp_path: Path) -> None:
    path = tmp_path / "semgrep.json"
    path.write_text(
        json.dumps(
            {"results": [{"check_id": "rule1", "path": "a.py",
                          "extra": {"severity": "ERROR", "message": "issue"}}]}
        ),
        encoding="utf-8",
    )
    findings = parse_semgrep(path)
    assert findings[0].rule_id == "rule1"
    assert findings[0].severity == "error"
    assert findings[0].file_path == "a.py"


def test_parse_snyk(tmp_path: Path) -> None:
    path = tmp_path / "snyk.json"
    path.write_text(
        json.dumps(
            {"vulnerabilities": [{"id": "SNYK-1", "severity": "high", "title": "RCE",
                                  "packageName": "lodash"}]}
        ),
        encoding="utf-8",
    )
    findings = parse_snyk(path)
    assert findings[0].rule_id == "SNYK-1"
    assert findings[0].file_path == "lodash"


def test_parse_github_checks_skips_success(tmp_path: Path) -> None:
    path = tmp_path / "checks.json"
    path.write_text(
        json.dumps(
            {"check_runs": [
                {"name": "build", "conclusion": "success"},
                {"name": "lint", "conclusion": "failure"},
            ]}
        ),
        encoding="utf-8",
    )
    findings = parse_github_checks(path)
    assert len(findings) == 1
    assert findings[0].rule_id == "lint"


def test_store_roundtrip(tmp_path: Path) -> None:
    store = ImportsStore(tmp_path)
    path = tmp_path / "snyk.json"
    path.write_text(json.dumps({"vulnerabilities": [{"id": "S1", "severity": "low"}]}), "utf-8")
    count = store.add_many(parse_snyk(path))
    assert count == 1
    assert store.list()[0].source_tool == "snyk"
