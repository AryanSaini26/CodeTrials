"""AgentOps design-partner (pilot) package.

Generates an honest pilot package for design partners: install, privacy, quickstart, a sample
report, a sample routing policy, sample GitHub artifacts, and demo scripts. No fake traction or
customer claims are included.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class PilotResult:
    directory: Path
    files: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"directory": str(self.directory), "files": list(self.files)}


_SAMPLE_POLICY = """version: "1.0"
task_routing:
  docs:
    preferred_agent: claude-code
    fallback_agent: codex
    max_attempts: 2
    guardrails:
      - standard
  bugfix:
    preferred_agent: cursor
    fallback_agent: codex
    max_attempts: 2
    guardrails:
      - pr_firewall
  auth_change:
    decision: human_required
    guardrails:
      - appsec_validation_required
      - release_assurance_required
      - codeowners_approval
  unknown:
    decision: shadow_only
    guardrails:
      - pr_firewall
"""

_SAMPLE_PR_COMMENT = """<!-- codetrials-agentops-comment:v1 -->

## CodeTrials AgentOps Decision

**Decision:** PAUSE AGENT RUN

**Recommended action:** Switch to fallback agent or require human review
**Observed agent:** Claude Code
**Recommended fallback:** Codex
**Confidence:** Medium

**Why**
- Current run touched CI outside the task plan.
- Current run added a test skip.

**Verification**
```bash
codetrials agentops proof verify agentops-proof.json
```
"""


def build_pilot_package(out_dir: Path) -> PilotResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    files: list[str] = []

    def _write(name: str, content: str) -> None:
        (out_dir / name).write_text(content, encoding="utf-8")
        files.append(name)

    _write("README.md",
           "# CodeTrials AgentOps pilot package\n\n"
           "A local-first, vendor-neutral control layer for AI coding agents. This package helps a "
           "design partner run AgentOps on their own repository, offline, with no data leaving "
           "their machine.\n\n"
           "See quickstart.md to get started in a few minutes.\n")
    _write("install.md",
           "# Install\n\n"
           "```bash\nuv sync --all-groups\nuv run codetrials agentops --help\n```\n")
    _write("privacy.md",
           "# Privacy\n\n"
           "AgentOps is local-first. Public artifacts contain only categories, buckets, decisions, "
           "reason codes, hashes, and signatures. They never contain source code, diffs, logs, "
           "prompts, file paths, repo/company names, usernames, emails, secrets, tokens, or "
           "customer/payment/database data.\n")
    _write("quickstart.md",
           "# Quickstart\n\n"
           "```bash\n"
           "codetrials agentops init\n"
           "codetrials agentops tasks mine --from-github-fixture fixtures/agentops/"
           "github-history.json\n"
           "codetrials agentops tasks classify\n"
           "codetrials agentops agents register fixture-good\n"
           "codetrials agentops agents register fixture-risky\n"
           "codetrials agentops benchmark create --agents fixture-good,fixture-risky\n"
           "codetrials agentops benchmark run\n"
           "codetrials agentops benchmark normalize\n"
           "codetrials agentops trust build\n"
           "codetrials agentops routing-policy compile\n"
           "codetrials agentops route "
           "--issue fixtures/agentops/issues/backend-validation-bug.json\n"
           "codetrials agentops report --out agentops-report.html\n"
           "```\n")
    _write("sample-routing-policy.yaml", _SAMPLE_POLICY)
    _write("sample-pr-comment.md", _SAMPLE_PR_COMMENT)
    _write("sample-report.html",
           "<!doctype html><html><head><meta charset='utf-8'>"
           "<title>Sample AgentOps report</title></head><body>"
           "<h1>Sample AgentOps report</h1>"
           "<p>Public-safe sample. Generate a real one with "
           "<code>codetrials agentops report</code>.</p></body></html>\n")
    _write("sample-email.md",
           "# Sample partner email\n\n"
           "Subject: Trying CodeTrials AgentOps on our repo\n\n"
           "Hi team — we ran CodeTrials AgentOps locally on a sample repo. It classified "
           "our tasks, "
           "benchmarked fixture agents, and flagged a risky run before it became a bad PR. "
           "Everything stayed on our machine. Happy to share the public-safe report.\n")
    _write("feedback-form.md",
           "# Feedback form\n\n"
           "1. Did routing recommendations match your intuition? (yes/partly/no)\n"
           "2. Did early-warning catch risky runs? (yes/partly/no)\n"
           "3. What task categories mattered most?\n"
           "4. What would make this a daily tool?\n")
    _write("demo-script-3min.md",
           "# 3-minute demo\n\n"
           "1. `agentops tasks mine` + `classify` — show the task categories.\n"
           "2. `trust build` — show the repo-specific trust matrix.\n"
           "3. `route` a new bugfix issue — show the recommended agent + guardrails.\n"
           "4. `monitor evaluate` a risky trace — show the pause + reason codes.\n"
           "5. `proof verify` — show the decision is independently verifiable.\n")
    _write("demo-script-10min.md",
           "# 10-minute demo\n\n"
           "Full north-star: mine -> classify -> register agents -> benchmark -> trust -> routing "
           "policy -> route -> shadow -> ingest trace -> prefix features -> monitor -> "
           "intervention "
           "-> fallback/handoff -> proof -> report -> GitHub artifacts.\n\n"
           "Emphasize: local-first, evidence-bounded trust, early-warning before a bad PR, and "
           "verifiable proof. No auto-run, no auto-merge, no auto-rollback.\n")
    return PilotResult(out_dir, tuple(sorted(files)))


def pilot_report_html(directory: Path) -> str:
    files = sorted(p.name for p in directory.iterdir()) if directory.is_dir() else []
    rows = "".join(f"<li>{name}</li>" for name in files)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentOps pilot report</title></head><body>"
        "<h1>CodeTrials AgentOps pilot report</h1>"
        "<p>Public-safe pilot package summary. No traction or customer claims.</p>"
        f"<ul>{rows}</ul></body></html>\n"
    )
