"""Pilot-conversion workflow packaging for the Public Launch Surface."""

from __future__ import annotations

import re
from pathlib import Path

from codetrials.launch.mutual_action_plan import write_map
from codetrials.launch.proposal import write_proposal
from codetrials.launch.scope import write_scope
from codetrials.launch.security_review import build_security_review_package
from codetrials.launch.success_criteria import write_success_criteria
from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

PILOT_CONVERSION_PACKAGE_ITEMS: tuple[str, ...] = (
    "pilot_scope",
    "mutual_action_plan",
    "success_criteria",
    "security_review_package",
    "proposal",
    "followup_email",
    "decision_checklist",
)

_PACKAGE_PATHS: dict[str, str] = {
    "pilot_scope": "pilot_scope.md",
    "mutual_action_plan": "mutual_action_plan.md",
    "success_criteria": "success_criteria.json",
    "security_review_package": "security_review_package",
    "proposal": "proposal.md",
    "followup_email": "followup_email.md",
    "decision_checklist": "decision_checklist.md",
}

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company_name|"
    r"customer_name|repo_name|repository_name)"
)


def render_pilot_conversion_plan() -> str:
    """Render a source-free pilot conversion plan."""

    return """# CodeTrials Pilot Conversion Plan

Label: local_demo / sample. Source-free planning artifact.

## Goal

Convert a qualified discovery/demo lead into a narrow AI Coding Agent Security Assessment pilot
without collecting names, emails, companies, URLs, repositories, source code, prompts, raw logs,
diffs, or secrets.

## Inputs

- Source-free call score or pipeline stage.
- Accepted privacy requirements and pilot scope profile.
- Sample report gallery and demo microsite reviewed by the buyer.
- v3.0 Launch Kit scope, mutual action plan, success criteria, security review, and proposal.

## Steps

1. Confirm pilot fit and red flags.
2. Generate the pilot conversion checklist.
3. Generate the package artifacts.
4. Review source-free privacy boundaries and limitations.
5. Ask for a continue, pause, paid assessment, paid pilot, or no-fit decision.

## Outputs

- Pilot scope.
- Mutual action plan.
- Success criteria.
- Security review package.
- Proposal.
- Follow-up email draft.
- Decision checklist.
"""


def render_pilot_conversion_checklist() -> str:
    """Render a source-free pilot conversion checklist."""

    return """# CodeTrials Pilot Conversion Checklist

Label: local_demo / sample. Source-free checklist.

- [ ] Call score is medium or high, or a reviewer explicitly overrides with a reason code.
- [ ] Buyer has reviewed sample reports and understands limitations.
- [ ] Privacy boundaries exclude source code, prompts, raw logs, diffs, repositories, names,
      emails, companies, URLs, and secrets.
- [ ] Pilot scope is narrow enough for a local-first assessment.
- [ ] Success criteria are measurable and source-free.
- [ ] Security review package is generated for review.
- [ ] Proposal and follow-up email draft are ready.
- [ ] Decision path is continue, pause, paid assessment, paid pilot, or no-fit.
"""


def render_followup_email() -> str:
    """Render a concise follow-up email draft without recipient identifiers."""

    return """# Source-Free Follow-Up Email Draft

Label: local_demo / sample. Replace placeholders manually before sending.

Thanks for reviewing the CodeTrials AI Coding Agent Security Assessment sample flow. Based on the
source-free discussion, the suggested next step is to review the attached pilot scope, mutual action
plan, success criteria, security review package, proposal, and decision checklist.

The proposed pilot remains local-first and source-free unless a separate approval expands the data
flow. It does not require source code, prompts, raw logs, diffs, repositories, names, emails,
companies, URLs, or secrets.
"""


def render_decision_checklist() -> str:
    """Render the pilot decision checklist."""

    return """# Pilot Decision Checklist

Label: local_demo / sample. Source-free decision artifact.

## Continue

- Scope and privacy boundaries are accepted.
- Evidence needs match the AI Coding Agent Security Assessment deliverables.
- Success criteria are measurable without private source artifacts.

## Pause

- Required stakeholders or approved fixture categories are unavailable.
- Risk questions need more internal review before pilot scoping.

## No Fit

- The buyer needs hosted SaaS, formal certification, legal advice, or broad automation before a
  local source-free assessment.

## Decision

Record only a category: continue, pause, paid_assessment, paid_pilot, or no_fit.
"""


def write_pilot_conversion_plan(out: Path) -> Path:
    """Write the pilot conversion plan."""

    return _write_text(out, render_pilot_conversion_plan())


def write_pilot_conversion_checklist(out: Path) -> Path:
    """Write the pilot conversion checklist."""

    return _write_text(out, render_pilot_conversion_checklist())


def build_pilot_conversion_package(out: Path) -> Path:
    """Build the complete pilot conversion package using v3.0 Launch Kit artifacts."""

    out.mkdir(parents=True, exist_ok=True)
    scope = write_scope(out / _PACKAGE_PATHS["pilot_scope"], "github-mcp-ci")
    write_map(out / _PACKAGE_PATHS["mutual_action_plan"], "14-day", scope_path=scope)
    write_success_criteria(out / _PACKAGE_PATHS["success_criteria"], "github-mcp-ci")
    build_security_review_package(out / _PACKAGE_PATHS["security_review_package"])
    write_proposal(out / _PACKAGE_PATHS["proposal"], "design-partner")
    _write_text(out / _PACKAGE_PATHS["followup_email"], render_followup_email())
    _write_text(out / _PACKAGE_PATHS["decision_checklist"], render_decision_checklist())
    issues = validate_pilot_conversion_package(out)
    if issues:
        raise ValueError(f"invalid pilot conversion package: {', '.join(issues)}")
    return out


def validate_pilot_conversion_package(path: Path) -> list[str]:
    """Validate the package layout and source-free public safety."""

    issues: list[str] = []
    if not path.is_dir():
        return [f"pilot conversion package not found: {path}"]
    for item in PILOT_CONVERSION_PACKAGE_ITEMS:
        relative = _PACKAGE_PATHS[item]
        target = path / relative
        if item == "security_review_package":
            if not target.is_dir():
                issues.append(f"missing {item}")
            continue
        if not target.is_file():
            issues.append(f"missing {item}")
            continue
        issues.extend(f"{relative}: {issue}" for issue in validate_pilot_conversion_text(target))
    return sorted(set(issues))


def validate_pilot_conversion_text(path: Path) -> list[str]:
    """Validate a generated text artifact."""

    text = path.read_text(encoding="utf-8")
    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered and "source-free" not in lowered:
        issues.append("missing source-free or local_demo language")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact text")
    if scan_and_redact(text, f"market-pilot-conversion:{path.name}").matches:
        issues.append("contains secret-like text")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))


def _write_text(out: Path, text: str) -> Path:
    issues = _validate_text_blob(text)
    if issues:
        raise ValueError(f"invalid pilot conversion artifact: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def _validate_text_blob(text: str) -> list[str]:
    tmp = Path("artifact.md")
    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "source-free" not in lowered:
        issues.append("missing local_demo/sample or source-free language")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact text")
    if scan_and_redact(text, f"market-pilot-conversion:{tmp.name}").matches:
        issues.append("contains secret-like text")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))
