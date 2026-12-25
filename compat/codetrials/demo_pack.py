"""Generate a polished CodeTrials demo pack for design partners and investors."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class DemoPackResult:
    out_dir: Path
    files: tuple[Path, ...]


_README = """# CodeTrials demo pack

This folder is a self-contained demo script for CodeTrials as the Agent Change
Verification Standard for AI-generated software changes.

## Story

1. An AI agent opens a risky PR.
2. CodeTrials detects agent-generated work.
3. CodeTrials produces an Agent Change Verification package.
4. The AI Agent PR Firewall blocks unsafe CI/security changes.
5. A reviewer gets a readable report, badge, policy proof, and verifier command.

Run `scripts/run-north-star.sh` from the repository root to rehearse the demo.
The screenshots folder contains placeholders so a team can drop in product
screenshots without changing the narrative.
"""

_SCRIPT = """#!/bin/sh
set -eu

uv run codetrials release check
uv run codetrials standard export --out .codetrials/standard/acv-package.json
uv run codetrials standard validate .codetrials/standard/acv-package.json
uv run codetrials verify-standard .codetrials/standard/acv-package.json
uv run codetrials firewall evaluate-pr --fixture github --mode report
uv run codetrials policy compile --repo . --risk-tolerance conservative \\
  --out codetrials.compiled.policy.yaml
uv run codetrials trust-index v2 build
uv run codetrials trust-index v2 report --out site/trust-index
"""

_FUNDING_NARRATIVE = """# Funding demo narrative

CodeTrials is no longer just an AI-agent governance app. It defines the
verification standard for AI-generated software changes.

The wedge is the AI Agent PR Firewall: detect agent PRs, verify provenance,
compile repo policy, generate an AI-SBOM, produce policy proofs, block unsafe
changes, and publish independently verifiable evidence.

Why this is defensible:

- Agent Change Verification packages create a portable evidence contract.
- The firewall makes the standard enforceable in real PR workflows.
- AI-SBOMs explain who/what changed the code and why.
- The policy compiler adapts the standard to each repository.
- Trust Index v2 turns aggregate verified outcomes into an honest benchmark.

The demo should end on the claim: CodeTrials does not just scan AI-generated
code; it proves whether an AI-generated change is safe enough to merge.
"""

_REPORT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>CodeTrials demo report</title>
<style>body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:880px;
margin:2rem auto;line-height:1.55}code{background:#f4f4f4;padding:.1rem .3rem}</style>
</head><body>
<h1>CodeTrials north-star demo</h1>
<p>Demonstrates ACV packages, PR Firewall enforcement, AI-SBOM evidence,
policy proof, verifier handoff, registry/badge output, and Trust Index v2.</p>
<ol>
<li>Generate an Agent Change Verification package.</li>
<li>Validate and verify the package offline.</li>
<li>Run the AI Agent PR Firewall against a risky PR fixture.</li>
<li>Compile conservative repo policy.</li>
<li>Generate public trust/verification artifacts.</li>
</ol>
</body></html>
"""


def generate_demo_pack(out_dir: Path) -> DemoPackResult:
    """Write a deterministic demo pack with scripts, reports, and placeholders."""
    files: list[Path] = []
    out_dir.mkdir(parents=True, exist_ok=True)

    entries = {
        "README.md": _README,
        "scripts/run-north-star.sh": _SCRIPT,
        "narrative/funding-narrative.md": _FUNDING_NARRATIVE,
        "reports/standard-report.html": _REPORT,
        "screenshots/README.md": (
            "# Screenshot placeholders\n\n"
            "Add screenshots named `01-firewall.png`, `02-acv-package.png`, "
            "`03-trust-index.png`, and `04-verifier.png`.\n"
        ),
        "examples/acv-package.sample.json": json.dumps(
            {
                "schema_version": "agent-change-verification/v1",
                "producer": "CodeTrials",
                "artifact": "sample-only",
                "contains_private_code": False,
            },
            indent=2,
        )
        + "\n",
    }
    for relative, content in entries.items():
        path = out_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        files.append(path)
    script = out_dir / "scripts" / "run-north-star.sh"
    script.chmod(0o755)
    return DemoPackResult(out_dir=out_dir, files=tuple(files))
