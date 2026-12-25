"""Public-safe sample report gallery generation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any, cast

from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

REPORT_GALLERY_SAMPLES: tuple[str, ...] = (
    "console_report",
    "sensor_report",
    "adr_report",
    "trust_report",
    "security_review_package",
    "proof_verification",
    "assessment_summary",
)

_SAMPLE_TITLES: dict[str, str] = {
    "console_report": "Console Report",
    "sensor_report": "Sensor Report",
    "adr_report": "ADR Incident Report",
    "trust_report": "Trust Report",
    "security_review_package": "Security Review Package",
    "proof_verification": "Proof Verification",
    "assessment_summary": "Assessment Summary",
}

_SAMPLE_SUMMARIES: dict[str, str] = {
    "console_report": (
        "Sample console overview with source-free status, evidence categories, proof state, "
        "and local_demo operational posture."
    ),
    "sensor_report": (
        "Sample telemetry report summarizing source-free agent, GitHub, MCP, and CI signal "
        "categories without raw logs or private project identifiers."
    ),
    "adr_report": (
        "Sample ADR incident report with source-free risky-behavior categories, response state, "
        "recovery guidance, and evidence references."
    ),
    "trust_report": (
        "Sample trust report with source-free control coverage, evidence freshness, proof state, "
        "and buyer-reviewable gaps."
    ),
    "security_review_package": (
        "Sample security review package describing assessment scope, privacy boundaries, "
        "permissions, limitations, and local verification material."
    ),
    "proof_verification": (
        "Sample proof verification result with artifact hashes and verification state, without "
        "revealing source code, prompts, logs, diffs, names, repositories, URLs, or secrets."
    ),
    "assessment_summary": (
        "Sample assessment summary with source-free risks, control-validation highlights, "
        "limitations, recommended next steps, and pilot scope."
    ),
}

_CANDIDATE_PATHS: dict[str, tuple[str, ...]] = {
    "console_report": (
        "console-report.html",
        "console-report.json",
        "console/report.html",
        "console/report.json",
        "latest/reports/console-report.html",
    ),
    "sensor_report": (
        "sensor-report.html",
        "sensor-report.json",
        "sensor/report.html",
        "sensor/report.json",
        "latest/reports/sensor-report.html",
    ),
    "adr_report": (
        "adr-report.html",
        "adr-report.json",
        "adr/report.html",
        "adr/report.json",
        "latest/reports/adr-report.html",
    ),
    "trust_report": (
        "trust-report.html",
        "trust-report.json",
        "trust/report.html",
        "trust/report.json",
        "latest/reports/trust-report.html",
    ),
    "security_review_package": (
        "launch-security-review-package/README.md",
        "security-review-package/README.md",
        "latest/launch-security-review-package/README.md",
        "latest/security-review-package/README.md",
    ),
    "proof_verification": (
        "proof-verification.json",
        "sample-proof-verification.json",
        "latest/proof-verification.json",
        "latest/launch-security-review-package/sample-proof-verification.json",
    ),
    "assessment_summary": (
        "assessment-summary.md",
        "launch-assessment-summary.md",
        "latest/assessment/executive-summary.md",
        "latest/reports/assessment-summary.md",
    ),
}

_EMAIL = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
_ABSOLUTE_URL = re.compile(r"(?i)\bhttps?://[^\s\"'<>]+")
_PRIVATE_TERMS: tuple[str, ...] = (
    "customer_logo",
    "real customer",
    "production customer",
    "source_code",
    "raw_prompt",
    "raw_log",
    "raw_diff",
    "repository_url",
    "repo_url",
)


@dataclass(frozen=True, slots=True)
class GallerySample:
    """One public-safe gallery sample card."""

    key: str
    title: str
    status: str
    label: str
    proof_status: str
    summary: str
    source_path: str | None = None
    artifact_hash: str | None = None
    artifact_size: int | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "artifact_hash": self.artifact_hash,
            "artifact_size": self.artifact_size,
            "key": self.key,
            "label": self.label,
            "proof_status": self.proof_status,
            "source_path": self.source_path,
            "status": self.status,
            "summary": self.summary,
            "title": self.title,
        }


@dataclass(frozen=True, slots=True)
class ReportGallery:
    """Generated report-gallery manifest."""

    label: str
    source_root: str
    samples: tuple[GallerySample, ...]
    warnings: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "samples": [sample.as_dict() for sample in self.samples],
            "source_root": self.source_root,
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class GalleryValidation:
    """Validation result where warnings do not fail the gallery."""

    errors: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _find_sample_source(source: Path, key: str) -> Path | None:
    for relative in _CANDIDATE_PATHS[key]:
        candidate = source / relative
        if candidate.is_file():
            return candidate
    return None


def build_report_gallery(source: Path) -> ReportGallery:
    """Build a source-free gallery manifest from local artifact presence."""

    samples: list[GallerySample] = []
    warnings: list[str] = []
    source_root = str(source)
    for key in REPORT_GALLERY_SAMPLES:
        title = _SAMPLE_TITLES[key]
        found = _find_sample_source(source, key)
        if found is None:
            warnings.append(f"missing sample artifact for {key}")
            samples.append(
                GallerySample(
                    key=key,
                    title=title,
                    status="missing",
                    label="local_demo / sample",
                    proof_status="not available",
                    summary=(
                        f"{_SAMPLE_SUMMARIES[key]} This local_demo sample is currently missing "
                        "from the source artifact directory."
                    ),
                )
            )
            continue
        samples.append(
            GallerySample(
                key=key,
                title=title,
                status="available",
                label="local_demo / sample",
                proof_status="hash recorded",
                summary=(
                    f"{_SAMPLE_SUMMARIES[key]} A local artifact was found and represented only "
                    "by source-free metadata."
                ),
                source_path=str(found.relative_to(source)),
                artifact_hash=_hash_file(found),
                artifact_size=found.stat().st_size,
            )
        )
    return ReportGallery(
        label="local_demo / sample",
        source_root=source_root,
        samples=tuple(samples),
        warnings=tuple(warnings),
    )


def _render_sample_page(sample: GallerySample) -> str:
    metadata = [
        ("Status", sample.status),
        ("Label", sample.label),
        ("Proof status", sample.proof_status),
        ("Source path", sample.source_path or "missing"),
        ("Artifact hash", sample.artifact_hash or "missing"),
        (
            "Artifact size",
            str(sample.artifact_size) if sample.artifact_size is not None else "missing",
        ),
    ]
    rows = "\n".join(
        f"<tr><th>{escape(name)}</th><td>{escape(value)}</td></tr>" for name, value in metadata
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>CodeTrials Sample - {escape(sample.title)}</title></head><body>"
        "<p><strong>Label:</strong> local_demo / sample. Source-free public sample.</p>"
        f"<h1>{escape(sample.title)}</h1>"
        f"<p>{escape(sample.summary)}</p>"
        "<table>"
        f"{rows}"
        "</table>"
        "<p><a href='index.html'>Back to sample report gallery</a></p>"
        "</body></html>\n"
    )


def render_report_gallery_index(gallery: ReportGallery) -> str:
    """Render the gallery index as standalone HTML."""

    cards: list[str] = []
    for sample in gallery.samples:
        cards.append(
            "<li>"
            f"<a href='{escape(sample.key)}.html'>{escape(sample.title)}</a> "
            f"— {escape(sample.status)}; proof: {escape(sample.proof_status)}; "
            f"label: {escape(sample.label)}"
            "</li>"
        )
    warning_items = "\n".join(f"<li>{escape(warning)}</li>" for warning in gallery.warnings)
    warnings = (
        f"<h2>Warnings</h2><ul>{warning_items}</ul>" if gallery.warnings else "<p>No warnings.</p>"
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Sample Report Gallery</title></head><body>"
        "<p><strong>Label:</strong> local_demo / sample. Source-free public gallery.</p>"
        "<h1>CodeTrials Sample Report Gallery</h1>"
        "<p>This gallery shows public-safe sample report categories and source-free metadata. "
        "It does not publish source code, prompts, raw logs, diffs, repo names, URLs, secrets, "
        "names, emails, fake customers, production adoption claims, or testimonials.</p>"
        "<ul>"
        f"{''.join(cards)}"
        "</ul>"
        f"{warnings}"
        "</body></html>\n"
    )


def generate_report_gallery(source: Path, out: Path) -> ReportGallery:
    """Generate a static public-safe report gallery."""

    gallery = build_report_gallery(source)
    out.mkdir(parents=True, exist_ok=True)
    manifest = gallery.as_dict()
    out.joinpath("gallery.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    out.joinpath("warnings.json").write_text(
        json.dumps({"warnings": list(gallery.warnings)}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    out.joinpath("index.html").write_text(render_report_gallery_index(gallery), encoding="utf-8")
    for sample in gallery.samples:
        out.joinpath(f"{sample.key}.html").write_text(
            _render_sample_page(sample),
            encoding="utf-8",
        )
    return gallery


def _validate_public_safe_text(filename: str, text: str) -> list[str]:
    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "sample" not in lowered:
        issues.append(f"{filename} missing local_demo/sample label")
    if "source-free" not in lowered:
        issues.append(f"{filename} missing source-free language")
    if scan_and_redact(text, f"market-report-gallery:{filename}").matches:
        issues.append(f"{filename} contains secret-like text")
    if _EMAIL.search(text):
        issues.append(f"{filename} contains email-like text")
    if _ABSOLUTE_URL.search(text):
        issues.append(f"{filename} contains absolute URL")
    for phrase in _PRIVATE_TERMS:
        if phrase in lowered:
            issues.append(f"{filename} contains forbidden private-data phrase: {phrase}")
    issues.extend(f"{filename}: {issue}" for issue in validate_positioning_text(text))
    return issues


def validate_report_gallery(path: Path) -> GalleryValidation:
    """Validate the generated report gallery."""

    errors: list[str] = []
    warnings: list[str] = []
    if not path.is_dir():
        return GalleryValidation(errors=(f"report gallery not found: {path}",), warnings=())
    required_files = ["index.html", "gallery.json", "warnings.json"]
    required_files.extend(f"{sample}.html" for sample in REPORT_GALLERY_SAMPLES)
    for filename in required_files:
        file_path = path / filename
        if not file_path.is_file():
            errors.append(f"missing {filename}")
            continue
        if filename.endswith(".html"):
            text = file_path.read_text(encoding="utf-8")
            errors.extend(_validate_public_safe_text(filename, text))
    try:
        raw_manifest = json.loads((path / "gallery.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"invalid gallery.json: {error}")
        raw_manifest: object = {}
    if isinstance(raw_manifest, dict):
        manifest = cast(dict[str, Any], raw_manifest)
        raw_samples = manifest.get("samples")
        if not isinstance(raw_samples, list):
            errors.append("gallery.json missing samples")
        else:
            samples = cast(list[object], raw_samples)
            keys = {
                cast(dict[str, Any], sample).get("key")
                for sample in samples
                if isinstance(sample, dict)
                and isinstance(cast(dict[str, Any], sample).get("key"), str)
            }
            for sample in REPORT_GALLERY_SAMPLES:
                if sample not in keys:
                    errors.append(f"gallery.json missing sample {sample}")
            for sample in samples:
                if not isinstance(sample, dict):
                    continue
                sample_obj = cast(dict[str, Any], sample)
                key = sample_obj.get("key")
                if sample_obj.get("status") == "missing" and isinstance(key, str):
                    warnings.append(f"missing sample artifact for {key}")
    return GalleryValidation(
        errors=tuple(sorted(set(errors))),
        warnings=tuple(sorted(set(warnings))),
    )
