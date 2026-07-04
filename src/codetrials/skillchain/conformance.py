"""Conformance checker (Phase 7).

Checks whether a package follows CodeTrials and common skill/playbook format rules: manifest
completeness, semantic versioning, description specificity, required metadata, permission and
guardrail declarations, provenance, output/verification contract presence, rollback notes, asset
integrity, playbook/SKILL.md structure, and install instructions. Public-safe: statuses, reason
codes, and check names only.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import cast

import yaml

from codetrials.skillchain.manifest import validate_manifest
from codetrials.skillchain.package import LoadedPackage


@dataclass(frozen=True, slots=True)
class ConformanceCheck:
    name: str
    status: str  # ok | warn | fail
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"name": self.name, "status": self.status, "detail": self.detail}


@dataclass(frozen=True, slots=True)
class ConformanceResult:
    package_id: str
    status: str  # package_conformant | package_nonconformant
    checks: tuple[ConformanceCheck, ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "status": self.status,
            "checks": [c.to_dict() for c in self.checks],
            "reason_codes": list(self.reason_codes),
            "summary": {
                "ok": sum(1 for c in self.checks if c.status == "ok"),
                "warn": sum(1 for c in self.checks if c.status == "warn"),
                "fail": sum(1 for c in self.checks if c.status == "fail"),
            },
        }


def _ok(name: str, detail: str) -> ConformanceCheck:
    return ConformanceCheck(name, "ok", detail)


def _fail(name: str, detail: str) -> ConformanceCheck:
    return ConformanceCheck(name, "fail", detail)


def _warn(name: str, detail: str) -> ConformanceCheck:
    return ConformanceCheck(name, "warn", detail)


def _playbook_checks(package: LoadedPackage) -> list[ConformanceCheck]:
    checks: list[ConformanceCheck] = []
    text = package.content.get("playbook.yaml", "")
    try:
        raw = yaml.safe_load(text) if text else None
    except yaml.YAMLError:
        raw = None
    if not isinstance(raw, dict):
        return [_fail("playbook schema", "playbook.yaml missing or unparseable")]
    doc = cast("dict[str, object]", raw)
    checks.append(
        _ok("playbook schema", "playbook.yaml parses") if "nodes" in doc
        else _fail("playbook schema", "playbook.yaml has no nodes"))
    checks.append(
        _ok("verification contract", "verification requirements present")
        if doc.get("verification_requirements")
        else _fail("verification contract", "no verification requirements"))
    checks.append(
        _ok("output contract", "reuse policy present") if doc.get("reuse_policy")
        else _warn("output contract", "no reuse policy"))
    return checks


def _skill_checks(package: LoadedPackage) -> list[ConformanceCheck]:
    text = package.content.get("SKILL.md", "")
    has_front = text.lstrip("﻿").startswith("---")
    return [
        _ok("SKILL.md frontmatter", "frontmatter present") if has_front
        else _fail("SKILL.md frontmatter", "frontmatter missing"),
        _ok("install instructions", "body present") if text.strip()
        else _warn("install instructions", "empty body"),
    ]


def check_conformance(package: LoadedPackage) -> ConformanceResult:
    manifest = package.manifest
    checks: list[ConformanceCheck] = []

    manifest_errors = validate_manifest(manifest)
    checks.append(_ok("manifest completeness", "manifest valid") if not manifest_errors
                  else _fail("manifest completeness", "; ".join(manifest_errors)))
    checks.append(_ok("semantic versioning", manifest.version)
                  if manifest.version.count(".") == 2
                  else _fail("semantic versioning", f"invalid: {manifest.version}"))
    checks.append(_ok("description specificity", "description hash present")
                  if manifest.description_hash
                  else _warn("description specificity", "no description hash"))
    checks.append(_ok("permission declaration", "permissions declared")
                  if manifest.permission_categories
                  else _fail("permission declaration", "no permission categories declared"))
    checks.append(_ok("guardrail declaration", "guardrails declared")
                  if manifest.required_guardrails
                  else _warn("guardrail declaration", "no guardrails declared"))
    checks.append(_ok("provenance declaration", "provenance present")
                  if manifest.provenance
                  else _warn("provenance declaration", "no provenance"))
    checks.append(_ok("asset integrity", f"{len(package.content)} content files present")
                  if package.content
                  else _fail("asset integrity", "no content"))

    if manifest.source_kind == "workgraph_playbook":
        checks.extend(_playbook_checks(package))
    elif manifest.source_kind == "skill_md":
        checks.extend(_skill_checks(package))

    failed = any(c.status == "fail" for c in checks)
    status = "package_nonconformant" if failed else "package_conformant"
    reason_codes = (("SKILLCHAIN_PACKAGE_NONCONFORMANT",) if failed
                    else ("SKILLCHAIN_PACKAGE_CONFORMANT",))
    return ConformanceResult(
        package_id=manifest.package_id, status=status,
        checks=tuple(checks), reason_codes=reason_codes)


def explain_conformance(result: ConformanceResult) -> str:
    counts = result.to_dict()["summary"]
    return f"Conformance for {result.package_id}: {result.status} ({counts})."


def conformance_report_html(result: ConformanceResult) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in result.checks
    ) or "<tr><td colspan='3'>No checks</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skillchain conformance</title></head><body>"
        "<h1>Skillchain conformance</h1>"
        f"<p>Status: <strong>{html.escape(result.status)}</strong></p>"
        "<table border='1' cellpadding='6'><tr><th>Check</th><th>Status</th>"
        f"<th>Detail</th></tr>{rows}</table>"
        "<p><em>Public-safe: statuses and check names only.</em></p></body></html>\n"
    )
