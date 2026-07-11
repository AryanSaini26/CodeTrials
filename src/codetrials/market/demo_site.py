"""Self-contained Public Launch Surface demo microsite generation."""

from __future__ import annotations

from html import escape
from pathlib import Path

from codetrials.market.landing_page import PRIMARY_CTA
from codetrials.market.positioning import validate_positioning_text

DEMO_SITE_PAGES: tuple[str, ...] = (
    "overview",
    "setup",
    "source_free_telemetry",
    "agent_sessions",
    "adr_incident",
    "trust_center",
    "evidence_proof",
    "assessment_deliverables",
)

DEMO_SITE_SCENARIO = "ai-coding-agent-security-assessment"


def _title(page: str) -> str:
    return page.replace("_", " ").title()


def _page_body(page: str) -> str:
    bodies = {
        "overview": (
            "A local_demo walkthrough of the CodeTrials AI Coding Agent Security Assessment. "
            "The demo shows sample evidence only and does not claim customers, revenue, "
            "production adoption, or compliance certification."
        ),
        "setup": (
            "Setup starts with a local CodeTrials workspace, source-free configuration, and "
            "sample assessment inputs. No source code, prompts, raw logs, diffs, repo names, "
            "URLs, secrets, names, or emails are required for this public demo."
        ),
        "source_free_telemetry": (
            "Telemetry is represented as source-free summaries, labels, buckets, hashes, and "
            "sample event categories across GitHub, MCP, CI, and agent workflows."
        ),
        "agent_sessions": (
            "Agent-session examples show sample lifecycle, tool-use, verification, and outcome "
            "signals without private commands, prompts, logs, repositories, or identities."
        ),
        "adr_incident": (
            "ADR incident examples show how risky behavior can become a source-free finding, "
            "timeline, response note, and recovery recommendation."
        ),
        "trust_center": (
            "Trust Center examples show sample controls, evidence freshness, governance gaps, "
            "exceptions, proof references, and buyer-ready trust summaries."
        ),
        "evidence_proof": (
            "Evidence and proof examples show artifact hashes, signed proof concepts, and local "
            "verification steps that can be reviewed without exposing private project contents."
        ),
        "assessment_deliverables": (
            "Assessment deliverables include a sample report, source-free risk highlights, "
            "control-validation summary, limitations, recommended next steps, and pilot scope."
        ),
    }
    return bodies[page]


def render_demo_page(page: str) -> str:
    """Render one self-contained demo microsite page."""

    if page not in DEMO_SITE_PAGES:
        raise ValueError(f"unsupported demo site page: {page}")
    links = "\n".join(
        f"<li><a href='{escape(other)}.html'>{escape(_title(other))}</a></li>"
        for other in DEMO_SITE_PAGES
    )
    sample_report_link = "<a href='../reports/index.html'>sample report gallery</a>"
    body = _page_body(page)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>CodeTrials Demo - {escape(_title(page))}</title></head><body>"
        "<p><strong>Label:</strong> local_demo / sample. Source-free public demo.</p>"
        f"<h1>{escape(_title(page))}</h1>"
        f"<p>{escape(body)}</p>"
        f"<p>Related sample output: {sample_report_link}.</p>"
        f"<p>CTA: {escape(PRIMARY_CTA)}</p>"
        "<h2>Demo navigation</h2><ul>"
        f"{links}</ul>"
        "</body></html>\n"
    )


def render_demo_index() -> str:
    """Render the microsite index."""

    links = "\n".join(
        f"<li><a href='{escape(page)}.html'>{escape(_title(page))}</a></li>"
        for page in DEMO_SITE_PAGES
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Demo Microsite</title></head><body>"
        "<p><strong>Label:</strong> local_demo / sample. Source-free public demo.</p>"
        "<h1>CodeTrials AI Coding Agent Security Assessment Demo</h1>"
        "<p>This self-contained microsite explains the sample local demo flow. It does not "
        "claim customers, revenue, production adoption, compliance certification, testimonials, "
        "or logos.</p>"
        "<p><a href='../reports/index.html'>Open sample report gallery</a></p>"
        f"<p>CTA: {escape(PRIMARY_CTA)}</p>"
        f"<ul>{links}</ul>"
        "</body></html>\n"
    )


def generate_demo_site(
    out: Path,
    *,
    scenario: str = DEMO_SITE_SCENARIO,
) -> Path:
    """Generate the static demo microsite."""

    if scenario != DEMO_SITE_SCENARIO:
        raise ValueError(f"unsupported demo site scenario: {scenario}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render_demo_index(), encoding="utf-8")
    for page in DEMO_SITE_PAGES:
        (out / f"{page}.html").write_text(render_demo_page(page), encoding="utf-8")
    return out


def validate_demo_site(path: Path) -> list[str]:
    """Validate a generated demo microsite."""

    issues: list[str] = []
    if not path.is_dir():
        return [f"demo site not found: {path}"]
    required_files = ["index.html", *(f"{page}.html" for page in DEMO_SITE_PAGES)]
    for filename in required_files:
        file_path = path / filename
        if not file_path.is_file():
            issues.append(f"missing {filename}")
            continue
        text = file_path.read_text(encoding="utf-8")
        lowered = text.lower()
        if "local_demo" not in lowered or "sample" not in lowered:
            issues.append(f"{filename} missing local_demo/sample label")
        if "../reports/index.html" not in text:
            issues.append(f"{filename} missing sample report link")
        if "source-free" not in lowered:
            issues.append(f"{filename} missing source-free language")
        issues.extend(f"{filename}: {issue}" for issue in validate_positioning_text(text))
    return sorted(set(issues))
