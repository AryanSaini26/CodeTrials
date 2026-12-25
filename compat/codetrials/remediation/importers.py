"""Scanner importers.

Convert existing scanner outputs (SARIF, Semgrep, npm audit, pip-audit, OSV, Dependabot,
secret scans, custom CodeTrials JSON) into normalized ``Finding`` objects. CodeTrials does
not replace scanners — it imports their findings. Raw messages and paths are reduced to a
category, a path hash, and a redacted public summary.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.remediation.model import (
    Finding,
    content_hash,
    line_bucket,
    new_finding_id,
)

IMPORT_FORMATS: tuple[str, ...] = (
    "sarif", "semgrep", "npm-audit", "pip-audit", "osv", "dependabot",
    "secret-scan", "custom",
)


class ImportError_(ValueError):
    pass


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _read_json(path: Path) -> object:
    if not path.is_file():
        raise ImportError_(f"file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ImportError_(f"invalid JSON: {error}") from error


def _records(doc: object, key: str) -> list[dict[str, object]]:
    """Return a list of dict records from a top-level list or a keyed list."""
    value: object = doc
    if isinstance(doc, dict):
        value = cast("dict[str, object]", doc).get(key, [])
    if isinstance(value, list):
        return [
            cast("dict[str, object]", item)
            for item in cast("list[object]", value)
            if isinstance(item, dict)
        ]
    return []


_CWE_CATEGORY = {
    "89": "sqli", "79": "xss", "22": "path_traversal", "78": "command_injection",
    "918": "ssrf", "502": "deserialization", "798": "secret", "287": "auth",
    "863": "auth", "94": "rce",
}
_RULE_KEYWORDS = (
    ("sqli", ("sql-injection", "sqli", "sql_injection")),
    ("xss", ("xss", "cross-site-scripting")),
    ("path_traversal", ("path-traversal", "pathtraversal")),
    ("command_injection", ("command-injection", "os-command", "shell-injection")),
    ("ssrf", ("ssrf", "server-side-request")),
    ("deserialization", ("deserial", "pickle", "yaml-load")),
    ("secret", ("secret", "hardcoded", "credential", "token")),
    ("auth", ("auth", "authorization", "access-control")),
)


def _category_from(cwe: str | None, rule: str) -> str:
    if cwe:
        number = cwe.upper().replace("CWE-", "")
        if number in _CWE_CATEGORY:
            return _CWE_CATEGORY[number]
    lowered = rule.lower()
    for category, keywords in _RULE_KEYWORDS:
        if any(k in lowered for k in keywords):
            return category
    return "unknown"


def _severity(raw: str) -> str:
    lowered = raw.lower()
    if lowered in ("critical", "error"):
        return "critical" if lowered == "critical" else "high"
    if lowered in ("high", "warning"):
        return "high" if lowered == "high" else "medium"
    if lowered in ("medium", "moderate"):
        return "medium"
    if lowered in ("low", "note", "info", "informational"):
        return "low"
    return "medium"


def _file_category(path: str | None) -> str:
    if not path:
        return "unknown"
    lowered = path.lower()
    if any(p in lowered for p in (".env", "secret", ".pem", "credential")):
        return "secret"
    if any(p in lowered for p in (".github/workflows", ".gitlab-ci", "jenkinsfile")):
        return "ci"
    if any(p in lowered for p in ("requirements", "package.json", "package-lock",
                                  "pyproject", "lock")):
        return "dependency"
    if any(p in lowered for p in ("test_", "_test", "/tests/", "spec.")):
        return "test"
    if any(p in lowered for p in ("terraform", "/infra/", ".tf", "k8s")):
        return "infra"
    if lowered.endswith((".py", ".ts", ".js", ".go", ".rb", ".java")):
        return "source"
    return "unknown"


def _build(
    source: str, source_id: str, category: str, severity: str, confidence: str,
    path: str | None, line: int | None, summary: str, *,
    cwe: str | None = None, cve: str | None = None, package: str | None = None,
    affected: str | None = None, fixed: str | None = None,
) -> Finding:
    path_hash = content_hash(path) if path else ""
    return Finding(
        finding_id=new_finding_id(f"{source}:{source_id}:{path}:{summary}"),
        source=source, source_finding_id=source_id, category=category,
        severity=severity, confidence=confidence,
        file_category=_file_category(path), path_hash=path_hash,
        line_bucket=line_bucket(line), public_safe_summary=summary[:120],
        created_at=_now(), cwe=cwe, cve=cve, package=package,
        affected_version=affected, fixed_version=fixed,
        raw_private_ref=f"{path}:{line}" if path else None,
    )


# --- SARIF ----------------------------------------------------------------------


def import_sarif(path: Path) -> list[Finding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[Finding] = []
    for run in cast("list[dict[str, object]]", doc.get("runs", []) or []):
        driver = cast("dict[str, object]",
                      cast("dict[str, object]", run.get("tool", {})).get("driver", {}))
        tool = str(driver.get("name", "sarif")).lower()
        rules = {
            str(r.get("id")): r
            for r in cast("list[dict[str, object]]", driver.get("rules", []) or [])
        }
        for result in cast("list[dict[str, object]]", run.get("results", []) or []):
            rule_id = str(result.get("ruleId", "rule"))
            level = str(result.get("level", "warning"))
            message = str(cast("dict[str, object]", result.get("message", {})).get("text", ""))
            path_str, line = _sarif_location(result)
            rule = rules.get(rule_id, {})
            cwe = _sarif_cwe(rule)
            findings.append(_build(
                "codeql" if "codeql" in tool else "semgrep" if "semgrep" in tool else "custom",
                rule_id, _category_from(cwe, rule_id), _severity(level), "high",
                path_str, line, message or rule_id, cwe=cwe,
            ))
    return findings


def _sarif_location(result: dict[str, object]) -> tuple[str | None, int | None]:
    locations = cast("list[dict[str, object]]", result.get("locations", []) or [])
    if not locations:
        return None, None
    phys = cast("dict[str, object]", locations[0].get("physicalLocation", {}))
    artifact = cast("dict[str, object]", phys.get("artifactLocation", {}))
    region = cast("dict[str, object]", phys.get("region", {}))
    uri = artifact.get("uri")
    line = region.get("startLine")
    return (str(uri) if uri else None, int(cast("int", line)) if line else None)


def _sarif_cwe(rule: dict[str, object]) -> str | None:
    props = cast("dict[str, object]", rule.get("properties", {}))
    tags = cast("list[str]", props.get("tags", []) or [])
    for tag in tags:
        match = re.search(r"CWE-(\d+)", str(tag), re.IGNORECASE)
        if match:
            return f"CWE-{int(match.group(1))}"
    return None


# --- Semgrep --------------------------------------------------------------------


def import_semgrep(path: Path) -> list[Finding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[Finding] = []
    for result in cast("list[dict[str, object]]", doc.get("results", []) or []):
        rule_id = str(result.get("check_id", "rule"))
        extra = cast("dict[str, object]", result.get("extra", {}))
        severity = _severity(str(extra.get("severity", "WARNING")))
        message = str(extra.get("message", rule_id))
        metadata = cast("dict[str, object]", extra.get("metadata", {}))
        cwe = _semgrep_cwe(metadata)
        path_str = str(result.get("path")) if result.get("path") else None
        start = result.get("start", {})
        line_no: int | None = None
        if isinstance(start, dict):
            value = cast("dict[str, object]", start).get("line")
            line_no = int(cast("int", value)) if value else None
        findings.append(_build(
            "semgrep", rule_id, _category_from(cwe, rule_id), severity, "high",
            path_str, line_no, message, cwe=cwe,
        ))
    return findings


def _semgrep_cwe(metadata: dict[str, object]) -> str | None:
    cwe = metadata.get("cwe")
    if isinstance(cwe, list) and cwe:
        first = cast("list[object]", cwe)[0]
        match = re.search(r"CWE-(\d+)", str(first), re.IGNORECASE)
        return f"CWE-{int(match.group(1))}" if match else None
    if isinstance(cwe, str):
        match = re.search(r"CWE-(\d+)", cwe, re.IGNORECASE)
        return f"CWE-{int(match.group(1))}" if match else None
    return None


# --- Dependency scanners --------------------------------------------------------


def import_npm_audit(path: Path) -> list[Finding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[Finding] = []
    vulns = cast("dict[str, object]", doc.get("vulnerabilities", {}) or {})
    for name, data in vulns.items():
        info = cast("dict[str, object]", data)
        severity = _severity(str(info.get("severity", "moderate")))
        via = info.get("via", [])
        cve = _first_cve(via)
        findings.append(_build(
            "npm_audit", str(name), "dependency", severity, "high",
            "package.json", None, f"vulnerable npm package {name}",
            cve=cve, package=str(name),
            affected=str(info.get("range", "")) or None,
            fixed=_npm_fixed(info),
        ))
    return findings


def _npm_fixed(info: dict[str, object]) -> str | None:
    fix = info.get("fixAvailable")
    if isinstance(fix, dict):
        return str(cast("dict[str, object]", fix).get("version", "")) or None
    return None


def _first_cve(via: object) -> str | None:
    if isinstance(via, list):
        for item in cast("list[object]", via):
            if isinstance(item, dict):
                url = str(cast("dict[str, object]", item).get("url", ""))
                match = re.search(r"(CVE-\d{4}-\d+)", url)
                if match:
                    return match.group(1)
    return None


def import_pip_audit(path: Path) -> list[Finding]:
    doc = _read_json(path)
    findings: list[Finding] = []
    for entry in _records(doc, "dependencies"):
        name = str(entry.get("name", "package"))
        version = str(entry.get("version", ""))
        for vuln in cast("list[dict[str, object]]", entry.get("vulns", []) or []):
            cve = _id_to_cve(str(vuln.get("id", "")))
            fixed = cast("list[str]", vuln.get("fix_versions", []) or [])
            findings.append(_build(
                "pip_audit", str(vuln.get("id", name)), "dependency", "high", "high",
                "requirements.txt", None, f"vulnerable pip package {name}",
                cve=cve, package=name, affected=version or None,
                fixed=fixed[0] if fixed else None,
            ))
    return findings


def import_osv(path: Path) -> list[Finding]:
    doc = cast("dict[str, object]", _read_json(path))
    findings: list[Finding] = []
    for result in cast("list[dict[str, object]]", doc.get("results", []) or []):
        for pkg in cast("list[dict[str, object]]", result.get("packages", []) or []):
            package = cast("dict[str, object]", pkg.get("package", {}))
            name = str(package.get("name", "package"))
            for vuln in cast("list[dict[str, object]]", pkg.get("vulnerabilities", []) or []):
                vid = str(vuln.get("id", name))
                findings.append(_build(
                    "osv", vid, "dependency", "high", "medium",
                    "requirements.txt", None, f"OSV advisory for {name}",
                    cve=_id_to_cve(vid), package=name,
                ))
    return findings


def import_dependabot(path: Path) -> list[Finding]:
    doc = _read_json(path)
    findings: list[Finding] = []
    for alert in _records(doc, "alerts"):
        advisory = cast("dict[str, object]", alert.get("security_advisory", {}))
        dep = cast("dict[str, object]", alert.get("dependency", {}))
        package = cast("dict[str, object]", dep.get("package", {}))
        name = str(package.get("name", "package"))
        severity = _severity(str(advisory.get("severity", "high")))
        cve = str(advisory.get("cve_id", "")) or None
        findings.append(_build(
            "dependabot", str(alert.get("number", name)), "dependency", severity, "high",
            "package.json", None, f"Dependabot alert for {name}",
            cve=cve, package=name,
        ))
    return findings


def import_secret_scan(path: Path) -> list[Finding]:
    doc = _read_json(path)
    findings: list[Finding] = []
    for item in _records(doc, "findings"):
        rule = str(item.get("RuleID", item.get("rule_id", "secret")))
        file_path = item.get("File") or item.get("file")
        line = item.get("StartLine") or item.get("line")
        findings.append(_build(
            "secret_scan", rule, "secret", "critical", "high",
            str(file_path) if file_path else None,
            int(cast("int", line)) if line else None,
            f"secret-like value detected ({rule})",
        ))
    return findings


def import_custom(path: Path) -> list[Finding]:
    doc = _read_json(path)
    findings: list[Finding] = []
    for record in _records(doc, "findings"):
        findings.append(_build(
            "custom", str(record.get("id", "finding")),
            str(record.get("category", "unknown")),
            _severity(str(record.get("severity", "medium"))),
            str(record.get("confidence", "medium")),
            str(record.get("path")) if record.get("path") else None,
            int(cast("int", record.get("line"))) if record.get("line") else None,
            str(record.get("summary", "custom finding")),
            cwe=str(record.get("cwe")) if record.get("cwe") else None,
            cve=str(record.get("cve")) if record.get("cve") else None,
            package=str(record.get("package")) if record.get("package") else None,
        ))
    return findings


def _id_to_cve(vid: str) -> str | None:
    match = re.search(r"(CVE-\d{4}-\d+)", vid)
    return match.group(1) if match else None


_DISPATCH = {
    "sarif": import_sarif,
    "semgrep": import_semgrep,
    "npm-audit": import_npm_audit,
    "pip-audit": import_pip_audit,
    "osv": import_osv,
    "dependabot": import_dependabot,
    "secret-scan": import_secret_scan,
    "custom": import_custom,
}


def import_findings(fmt: str, path: Path) -> list[Finding]:
    if fmt not in _DISPATCH:
        raise ImportError_(
            f"unknown format {fmt!r}; expected one of {', '.join(IMPORT_FORMATS)}"
        )
    return _DISPATCH[fmt](path)
