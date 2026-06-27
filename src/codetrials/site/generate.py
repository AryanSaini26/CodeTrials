"""Generate a polished static marketing/demo site from the repo.

Output is plain HTML deployable to GitHub Pages, Vercel, or Netlify. No private
code is included — only positioning copy and (optionally) demo screenshots.
"""

from __future__ import annotations

import html
import shutil
from dataclasses import dataclass
from pathlib import Path

SITE_PAGES = (
    "index",
    "demo",
    "benchmark",
    "security",
    "pricing",
    "docs",
    "request-benchmark",
)

STANDARD_SITE_PAGES = (
    "index",
    "schema",
    "docs",
    "examples",
    "verifier",
    "firewall",
    "funding-narrative",
)

_NAV = [
    ("index.html", "Home"),
    ("demo.html", "Demo"),
    ("benchmark.html", "Benchmark"),
    ("security.html", "Security"),
    ("pricing.html", "Pricing"),
    ("docs.html", "Docs"),
    ("request-benchmark.html", "Request a benchmark"),
]


@dataclass(frozen=True, slots=True)
class SiteResult:
    out_dir: Path
    pages: tuple[str, ...]
    screenshots: int


def _layout(title: str, body: str) -> str:
    nav = " · ".join(f'<a href="{href}">{html.escape(label)}</a>' for href, label in _NAV)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · CodeTrials</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:880px;
margin:0 auto;padding:1.5rem 1rem;color:#16181d;line-height:1.55}}
nav{{font-size:.9rem;margin-bottom:1.5rem}} nav a{{color:#2a5bd7;text-decoration:none}}
h1{{font-size:1.8rem}} .cta{{display:inline-block;background:#2a5bd7;color:#fff;
padding:.6rem 1rem;border-radius:6px;text-decoration:none;margin-top:1rem}}
code{{background:#f3f4f6;padding:.1rem .3rem;border-radius:4px}}
.muted{{color:#666}}
</style></head><body>
<nav>{nav}</nav>
{body}
<hr><p class="muted">CodeTrials — the independent trust layer for AI coding
agents. Local-first; your source code never leaves by default.</p>
</body></html>
"""


def _standard_layout(title: str, body: str) -> str:
    nav = " · ".join(
        f'<a href="{name}.html">{html.escape(label)}</a>'
        for name, label in (
            ("index", "Standard"),
            ("schema", "Schema"),
            ("docs", "Docs"),
            ("examples", "Examples"),
            ("verifier", "Verifier"),
            ("firewall", "PR Firewall"),
            ("funding-narrative", "Narrative"),
        )
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · CodeTrials Standard</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:960px;
margin:0 auto;padding:1.5rem 1rem;color:#16181d;line-height:1.55}}
nav{{font-size:.9rem;margin-bottom:1.5rem}} nav a{{color:#2a5bd7;text-decoration:none}}
h1{{font-size:1.8rem}} pre{{background:#f6f8fa;padding:1rem;overflow:auto}}
code{{background:#f3f4f6;padding:.1rem .3rem;border-radius:4px}}
.callout{{background:#eef6ff;border:1px solid #b7d7ff;padding:.8rem 1rem;border-radius:8px}}
</style></head><body>
<nav>{nav}</nav>
{body}
<hr><p>CodeTrials Agent Change Verification Standard — portable proof packages
for AI-generated software changes.</p>
</body></html>
"""


def _pages() -> dict[str, str]:
    return {
        "index": _layout(
            "Independent trust for AI coding agents",
            "<h1>Can this AI coding agent safely modify our codebase?</h1>"
            "<p>CodeTrials evaluates agent-generated pull requests independently — "
            "hidden checks, security analysis, a policy gate, and tamper-evident "
            "evidence — without uploading your source code by default.</p>"
            '<a class="cta" href="request-benchmark.html">Request a private '
            "benchmark</a>",
        ),
        "demo": _layout(
            "Demo",
            "<h1>See it in action</h1>"
            "<p>Run the self-contained demos locally — no API key required:</p>"
            "<pre><code>codetrials quickstart\n"
            "codetrials demo run --scenario risky-pr</code></pre>"
            '<p class="muted">Screenshots from the demos appear below when '
            "generated with <code>--screenshots</code>.</p>",
        ),
        "benchmark": _layout(
            "Agent Trust Index",
            "<h1>The CodeTrials Agent Trust Index</h1>"
            "<p>A recurring, independent benchmark of AI coding agents. Every "
            "leaderboard shows sample size, confidence intervals, and limitations — "
            "and a clear <strong>not a universal ranking</strong> warning.</p>"
            "<pre><code>codetrials trust-index publish 2026-q3 --out site/</code></pre>",
        ),
        "security": _layout(
            "Security",
            "<h1>Security and data handling</h1>"
            "<p>Local-first and self-hostable. Source code, raw diffs, logs, and "
            "secrets never leave your infrastructure by default; only a redacted "
            "summary is shared if you opt in.</p>"
            "<pre><code>codetrials security redaction-test\n"
            "codetrials procurement package --out procurement-package.zip</code></pre>",
        ),
        "pricing": _layout(
            "Pricing",
            "<h1>Pricing (hypotheses)</h1>"
            "<ul><li>Free design partner</li><li>Private reports $500-$2000</li>"
            "<li>Team beta $299/mo</li><li>Self-hosted beta $999/mo</li>"
            "<li>Enterprise custom</li></ul>"
            '<a class="cta" href="request-benchmark.html">Talk to us</a>',
        ),
        "docs": _layout(
            "Docs",
            "<h1>Documentation</h1>"
            "<p>Quickstart, architecture, security, pilots, and the Agent Trust "
            "Index are documented in the repository's <code>docs/</code> folder.</p>"
            "<pre><code>codetrials --help</code></pre>",
        ),
        "request-benchmark": _layout(
            "Request a benchmark",
            "<h1>Request a private benchmark</h1>"
            "<p>We will evaluate the agents your team uses on your task types and "
            "deliver a buyer-ready report — without uploading your source code by "
            "default.</p>"
            "<p>Open an issue or contact the maintainer listed in "
            "<code>SECURITY.md</code> to start a pilot.</p>",
        ),
    }


def _standard_pages() -> dict[str, str]:
    return {
        "index": _standard_layout(
            "Agent Change Verification Standard",
            "<h1>Agent Change Verification Standard</h1>"
            "<p class=\"callout\">Every AI-generated PR should ship with a "
            "machine-verifiable proof package: provenance, intent, changed files, "
            "runtime actions, policy decisions, AI-SBOM, verification evidence, "
            "approvals, and merge safety.</p>"
            "<pre><code>codetrials standard export --out acv-package.json\n"
            "codetrials standard validate acv-package.json\n"
            "codetrials verify-standard acv-package.json</code></pre>",
        ),
        "schema": _standard_layout(
            "Schema",
            "<h1>Public schema</h1>"
            "<p>The ACV package schema is versioned and can be validated offline.</p>"
            "<ul><li>Agent Change Record</li><li>Policy proof</li>"
            "<li>AI-SBOM</li><li>Evidence bundle hashes</li>"
            "<li>Signed attestation references</li></ul>",
        ),
        "docs": _standard_layout(
            "Documentation",
            "<h1>Documentation</h1>"
            "<p>Start with <code>docs/agent-change-standard.md</code>, then review "
            "policy proof, AI-SBOM, verifier, firewall, and registry docs.</p>",
        ),
        "examples": _standard_layout(
            "Examples",
            "<h1>Examples</h1>"
            "<p>Use the generated demo pack and local fixtures to show a risky PR "
            "being blocked while still producing complete audit evidence.</p>"
            "<pre><code>codetrials demo-pack generate --out demo-pack/\n"
            "codetrials firewall evaluate-pr --fixture github --mode report</code></pre>",
        ),
        "verifier": _standard_layout(
            "Verifier",
            "<h1>External verifier</h1>"
            "<p><code>codetrials-verify</code> verifies ACV packages, evidence zips, "
            "AI-SBOMs, and attestations without trusting the CodeTrials UI.</p>"
            "<pre><code>codetrials-verify acv-package.json</code></pre>",
        ),
        "firewall": _standard_layout(
            "AI Agent PR Firewall",
            "<h1>AI Agent PR Firewall</h1>"
            "<p>The firewall detects agent PRs, verifies provenance, compiles policy, "
            "runs checks, routes CODEOWNERS-aware approvals, and blocks unsafe "
            "agent-generated changes before merge.</p>",
        ),
        "funding-narrative": _standard_layout(
            "Funding narrative",
            "<h1>Why this can become a standard</h1>"
            "<p>CodeTrials ties together the standard package, PR Firewall, AI-SBOM, "
            "policy compiler, badges/registry, external verifier, and Trust Index. "
            "Competitors can copy features; portable evidence contracts and "
            "adoption workflows are harder to dislodge.</p>",
        ),
    }


def _copy_screenshots(repo_root: Path, out_dir: Path) -> int:
    candidates = [
        repo_root / "marketplace" / "screenshots",
        repo_root / "docs" / "screenshots",
    ]
    shots_dir = out_dir / "screenshots"
    count = 0
    for source in candidates:
        if not source.is_dir():
            continue
        shots_dir.mkdir(parents=True, exist_ok=True)
        for image in source.iterdir():
            if image.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".svg"):
                shutil.copy2(image, shots_dir / image.name)
                count += 1
    return count


def generate_site(repo_root: Path, out_dir: Path, *, screenshots: bool = False) -> SiteResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    pages = _pages()
    for name, content in pages.items():
        (out_dir / f"{name}.html").write_text(content, encoding="utf-8")
    shot_count = _copy_screenshots(repo_root, out_dir) if screenshots else 0
    return SiteResult(out_dir=out_dir, pages=tuple(pages), screenshots=shot_count)


def generate_standard_site(out_dir: Path) -> SiteResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    pages = _standard_pages()
    for name, content in pages.items():
        (out_dir / f"{name}.html").write_text(content, encoding="utf-8")
    (out_dir / "README.md").write_text(
        "# CodeTrials standard site\n\n"
        "Static pages for the Agent Change Verification Standard.\n",
        encoding="utf-8",
    )
    return SiteResult(out_dir=out_dir, pages=tuple(pages), screenshots=0)
