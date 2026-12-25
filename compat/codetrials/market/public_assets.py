"""Public asset privacy and honesty validation for the Public Launch Surface."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

PublicAssetState = Literal["public_assets_valid", "public_assets_invalid"]

TEXT_SUFFIXES: tuple[str, ...] = (
    ".css",
    ".html",
    ".htm",
    ".json",
    ".jsonl",
    ".md",
    ".txt",
    ".yaml",
    ".yml",
)

PRIVATE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"(?i)[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}")),
    ("url", re.compile(r"(?i)\b(?:https?://|www\.)\S+")),
    ("ip_address", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    (
        "private_placeholder",
        re.compile(
            r"(?i)\b(company_name|customer_name|repo_name|repository_name|user_name|"
            r"username|full_name|first_name|last_name|session_id|account_id|token)\b"
        ),
    ),
)

FAKE_CLAIM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("fake_customer", re.compile(r"(?i)\b(trusted by|customers include|customer logos)\b")),
    ("fake_testimonial", re.compile(r"(?i)\b(testimonial|what our customers say)\b")),
    (
        "fake_revenue",
        re.compile(r"(?i)\b(\$\d+|revenue|arr|mrr|roi|10x|cost savings guaranteed)\b"),
    ),
    (
        "fake_production",
        re.compile(
            r"(?i)\b(production proven|production deployment succeeded|production rollout "
            r"succeeded|production-ready for all)\b"
        ),
    ),
    (
        "fake_compliance",
        re.compile(
            r"(?i)\b(soc 2 certified|iso certified|eu ai act compliant|auditor approved|"
            r"compliance certified|audit approved)\b"
        ),
    ),
    ("unverified_proof", re.compile(r"(?i)\b(cryptographically guaranteed|tamper-proof)\b")),
)


class PublicAssetIssue(BaseModel):
    """One public asset validation issue."""

    model_config = ConfigDict(extra="forbid")

    severity: Literal["critical", "warning"] = "critical"
    category: str
    relative_path: str
    message: str
    context: str


class PublicAssetValidationReport(BaseModel):
    """Machine-readable public asset validation report."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    state: PublicAssetState
    root: str
    checked_files: list[str]
    skipped_files: list[str]
    issues: list[PublicAssetIssue]
    summary: str


@dataclass(frozen=True, slots=True)
class _CandidateFile:
    path: Path
    relative_path: str


def validate_public_assets(path: Path) -> PublicAssetValidationReport:
    """Validate a public asset path for private data and unsupported claims."""

    if not path.exists():
        issue = PublicAssetIssue(
            category="missing_path",
            relative_path=".",
            message=f"public asset path not found: {path}",
            context="missing",
        )
        return PublicAssetValidationReport(
            state="public_assets_invalid",
            root=str(path),
            checked_files=[],
            skipped_files=[],
            issues=[issue],
            summary="Public assets invalid: path not found.",
        )

    candidates, skipped = _candidate_files(path)
    issues: list[PublicAssetIssue] = []
    for candidate in candidates:
        try:
            text = candidate.path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            skipped.append(candidate.relative_path)
            continue
        issues.extend(_validate_text(candidate.relative_path, text))
    state: PublicAssetState = "public_assets_valid" if not issues else "public_assets_invalid"
    summary = (
        f"Public assets valid: checked {len(candidates)} text file(s)."
        if not issues
        else f"Public assets invalid: {len(issues)} issue(s) across {len(candidates)} file(s)."
    )
    return PublicAssetValidationReport(
        state=state,
        root=str(path),
        checked_files=[candidate.relative_path for candidate in candidates],
        skipped_files=sorted(set(skipped)),
        issues=issues,
        summary=summary,
    )


def write_public_asset_validation(path: Path, out: Path) -> PublicAssetValidationReport:
    """Validate public assets and write a stable JSON report."""

    report = validate_public_assets(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def load_public_asset_validation(path: Path) -> PublicAssetValidationReport:
    """Load a public asset validation report."""

    if not path.is_file():
        raise ValueError(f"public asset validation report not found: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid public asset validation json: {error}") from error
    return PublicAssetValidationReport.model_validate(payload)


def explain_public_asset_validation(path: Path) -> str:
    """Render a concise Markdown explanation for a validation report."""

    report = load_public_asset_validation(path)
    lines = [
        "# Public Asset Validation",
        "",
        f"State: `{report.state}`",
        f"Checked files: {len(report.checked_files)}",
        f"Skipped files: {len(report.skipped_files)}",
        f"Issues: {len(report.issues)}",
        "",
        "## Summary",
        "",
        report.summary,
        "",
    ]
    if report.issues:
        lines.extend(["## Issues", ""])
        lines.extend(
            f"- `{issue.relative_path}` — {issue.category}: {issue.message}"
            for issue in report.issues
        )
        lines.append("")
    else:
        lines.extend(
            [
                "## Result",
                "",
                "No forbidden private data, fake customer/revenue/production/compliance claims, "
                "or secret-like values were detected.",
                "",
            ]
        )
    return "\n".join(lines)


def _candidate_files(path: Path) -> tuple[list[_CandidateFile], list[str]]:
    root = path if path.is_dir() else path.parent
    files = [path] if path.is_file() else sorted(item for item in path.rglob("*") if item.is_file())
    candidates: list[_CandidateFile] = []
    skipped: list[str] = []
    for file_path in files:
        relative = file_path.relative_to(root).as_posix()
        if _is_managed_private_path(relative):
            skipped.append(relative)
            continue
        if file_path.suffix.lower() not in TEXT_SUFFIXES:
            skipped.append(relative)
            continue
        candidates.append(_CandidateFile(path=file_path, relative_path=relative))
    return candidates, skipped


def _validate_text(relative_path: str, text: str) -> list[PublicAssetIssue]:
    issues: list[PublicAssetIssue] = []
    lowered = text.lower()
    if "local_demo" not in lowered and "sample" not in lowered:
        issues.append(
            _issue(
                "unlabeled_demo_data",
                relative_path,
                "public assets must include a local_demo or sample label",
                "missing label",
            )
        )
    if scan_and_redact(text, f"market-public-assets:{relative_path}").matches:
        issues.append(
            _issue(
                "secret_like_value",
                relative_path,
                "secret-like value detected",
                "redacted secret-like match",
            )
        )
    for category, pattern in PRIVATE_PATTERNS:
        match = pattern.search(text)
        if match:
            issues.append(
                _issue(
                    category,
                    relative_path,
                    "forbidden private data detected",
                    _redacted_context(text, match.start(), match.end()),
                )
            )
    for category, pattern in FAKE_CLAIM_PATTERNS:
        match = pattern.search(text)
        if match:
            if _safe_negated_fake_category(lowered, category):
                continue
            issues.append(
                _issue(
                    category,
                    relative_path,
                    "unsupported public claim detected",
                    _redacted_context(text, match.start(), match.end()),
                )
            )
    for claim in validate_positioning_text(text):
        if _safe_negated_claim(lowered, claim):
            continue
        issues.append(
            _issue(
                "unsupported_positioning_claim",
                relative_path,
                f"unsupported public positioning claim: {claim}",
                claim,
            )
        )
    return issues


def _safe_negated_fake_category(lowered: str, category: str) -> bool:
    safe_phrases = {
        "fake_customer": (
            "does not claim customers",
            "does not claim customer logos",
            "no customer logos",
        ),
        "fake_testimonial": (
            "does not claim testimonials",
            "does not include testimonials",
            "no testimonials",
        ),
        "fake_revenue": (
            "does not claim customers, revenue",
            "does not claim revenue",
            "does not include revenue",
            "no revenue",
        ),
        "fake_production": (
            "does not claim production",
            "does not claim production adoption",
            "no production adoption",
        ),
        "fake_compliance": (
            "does not claim compliance",
            "does not claim compliance certification",
            "no compliance certification",
        ),
        "unverified_proof": (
            "does not claim cryptographically guaranteed",
            "not cryptographically guaranteed",
        ),
    }
    return any(phrase in lowered for phrase in safe_phrases.get(category, ()))


def _safe_negated_claim(lowered: str, claim: str) -> bool:
    safe_prefixes = (
        f"does not claim {claim}",
        f"do not claim {claim}",
        f"not a {claim}",
        f"no {claim}",
    )
    return any(prefix in lowered for prefix in safe_prefixes)


def _issue(category: str, relative_path: str, message: str, context: str) -> PublicAssetIssue:
    return PublicAssetIssue(
        severity="critical",
        category=category,
        relative_path=relative_path,
        message=message,
        context=context,
    )


def _redacted_context(text: str, start: int, end: int) -> str:
    prefix = text[max(0, start - 24) : start].replace("\n", " ")
    suffix = text[end : end + 24].replace("\n", " ")
    context = f"{prefix}[REDACTED]{suffix}".strip()
    for _, pattern in PRIVATE_PATTERNS:
        context = pattern.sub("[REDACTED]", context)
    context = re.sub(r"(?i)[a-z0-9._%+-]+@[a-z0-9.-]*", "[REDACTED]", context)
    return context


def _is_managed_private_path(relative: str) -> bool:
    parts = set(relative.split("/"))
    return bool(parts.intersection({".git", ".venv", "__pycache__", ".codetrials"}))
