"""Parsers that normalize third-party tool output into ImportedFinding."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True, slots=True)
class ImportedFinding:
    source_tool: str
    rule_id: str
    severity: str
    message: str
    file_path: str | None


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_junit(path: Path) -> list[ImportedFinding]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    findings: list[ImportedFinding] = []
    for suite in suites:
        for case in suite.findall("testcase"):
            failure = case.find("failure")
            if failure is None:
                failure = case.find("error")
            if failure is None:
                continue
            name = case.get("name", "test")
            findings.append(
                ImportedFinding(
                    "junit", "test_failure", "high",
                    f"{name}: {failure.get('message', 'failed')}",
                    case.get("classname"),
                )
            )
    return findings


def parse_sarif(path: Path) -> list[ImportedFinding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[ImportedFinding] = []
    runs = doc.get("runs", [])
    if not isinstance(runs, list):
        return findings
    for raw_run in cast("list[object]", runs):
        if not isinstance(raw_run, dict):
            continue
        run = cast("dict[str, object]", raw_run)
        tool = "sarif"
        driver = cast("dict[str, object]", cast("dict[str, object]", run.get("tool", {})).get(
            "driver", {}
        ))
        if isinstance(driver.get("name"), str):
            tool = str(driver["name"])
        for raw_result in cast("list[object]", run.get("results", []) or []):
            if not isinstance(raw_result, dict):
                continue
            result = cast("dict[str, object]", raw_result)
            message = ""
            msg = result.get("message")
            if isinstance(msg, dict):
                message = str(cast("dict[str, object]", msg).get("text", ""))
            findings.append(
                ImportedFinding(
                    tool, str(result.get("ruleId", "rule")),
                    str(result.get("level", "warning")), message, None,
                )
            )
    return findings


def parse_semgrep(path: Path) -> list[ImportedFinding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[ImportedFinding] = []
    for raw in cast("list[object]", doc.get("results", []) or []):
        if not isinstance(raw, dict):
            continue
        result = cast("dict[str, object]", raw)
        extra = cast("dict[str, object]", result.get("extra", {}))
        findings.append(
            ImportedFinding(
                "semgrep", str(result.get("check_id", "rule")),
                str(extra.get("severity", "warning")).lower(),
                str(extra.get("message", "")), cast("str | None", result.get("path")),
            )
        )
    return findings


def parse_snyk(path: Path) -> list[ImportedFinding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[ImportedFinding] = []
    for raw in cast("list[object]", doc.get("vulnerabilities", []) or []):
        if not isinstance(raw, dict):
            continue
        vuln = cast("dict[str, object]", raw)
        findings.append(
            ImportedFinding(
                "snyk", str(vuln.get("id", "vuln")),
                str(vuln.get("severity", "medium")).lower(),
                str(vuln.get("title", "")), str(vuln.get("packageName", "")) or None,
            )
        )
    return findings


def parse_github_checks(path: Path) -> list[ImportedFinding]:
    doc = cast("dict[str, object]", _read_json(path))
    runs = doc.get("check_runs", doc.get("runs", []))
    findings: list[ImportedFinding] = []
    if not isinstance(runs, list):
        return findings
    for raw in cast("list[object]", runs):
        if not isinstance(raw, dict):
            continue
        run = cast("dict[str, object]", raw)
        conclusion = str(run.get("conclusion", ""))
        if conclusion in ("success", "neutral", "skipped", ""):
            continue
        findings.append(
            ImportedFinding(
                "github-checks", str(run.get("name", "check")), "high",
                f"check {run.get('name')} concluded {conclusion}", None,
            )
        )
    return findings
