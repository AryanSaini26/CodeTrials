"""Assemble a procurement package zip from honest, self-contained docs."""

from __future__ import annotations

import zipfile
from pathlib import Path

_SECURITY_OVERVIEW = """\
# Security overview

CodeTrials is the independent trust layer for AI coding agents. It evaluates
agent-generated changes without taking custody of your source code.

- Local-first: runs on your machine or your self-hosted infrastructure.
- Source code, raw diffs, logs, prompts, and secrets never leave your
  infrastructure by default.
- Only a redacted report summary is shared if you explicitly opt in to cloud
  upload.
- Secret redaction runs before anything is stored or shared; reproduce it with
  `codetrials security redaction-test`.

We do not claim any certification we do not hold.
"""

_DPA = """\
# Data Processing Addendum (template)

This is a starting template for legal review. It is not legal advice.

- Roles: Customer is the controller; CodeTrials (self-hosted) processes no data
  on the vendor's behalf in the default local deployment.
- Data categories: redacted evaluation metrics only, when cloud upload is used.
- Subprocessors: see subprocessors.md.
- Deletion: see the retention and deletion controls in deployment-options.md.

Have your counsel adapt this template before signing.
"""

_ARCHITECTURE = """\
# Architecture overview

```text
agent work (PR / diff / Slack)
      | local or self-hosted
  ingestion + secret redaction
      | local
  verification + policy + evidence
      | local
  report  --opt-in, redacted only-->  hosted/self-hosted dashboard
```

Components: CLI engine, sandboxed runner, verification + policy gate, evidence
bundles, optional hosted report backend. The hosted backend stores redacted
report summaries only.
"""

_DEPLOYMENT = """\
# Deployment options

| Mode | Where data lives | Best for |
| --- | --- | --- |
| Local CLI | Your machine | Trials, individual developers |
| Self-hosted | Your infrastructure | Teams with data-residency needs |
| Hosted beta | CodeTrials backend (redacted summaries only) | Convenience |

Self-hosted and local modes never transmit source code, diffs, or logs.
Retention and deletion are configurable (`codetrials retention`, `codetrials
data delete-report`).
"""

_SUBPROCESSORS = """\
# Subprocessors

In local and self-hosted modes, CodeTrials uses **no** subprocessors for your
data — everything runs in your environment.

For the optional hosted beta, list the hosting provider(s) here before signing.
Keep this document current.
"""

_PRIVACY = """\
# Privacy

- We never collect source code, diffs, prompts, logs, secrets, file paths, repo
  names, GitHub usernames, org names, or PR titles/bodies by default.
- Telemetry is opt-in and limited to a strict field allowlist.
- Cloud uploads contain redacted report summaries only.

See the security overview and run `codetrials telemetry preview` and
`codetrials cloud upload --dry-run` to inspect exact payloads.
"""

_TERMS = """\
# Terms (template)

Starting template for legal review; not legal advice. Cover license scope,
acceptable use (acceptable-use.md), warranties, liability limits, and term/
termination. Adapt with counsel.
"""

_SUPPORT = """\
# Support policy

- Beta support is best-effort via the maintainer contact in SECURITY.md.
- Security issues: follow responsible disclosure (do not open public issues).
- Response targets are aspirational during beta and not contractual unless an
  SLA is agreed (sla-template.md).
"""

_SLA = """\
# SLA (template)

Template for negotiation; not in force unless explicitly agreed.

- Availability target: define for hosted deployments only.
- Support response targets: define by severity.
- Remedies: define service credits if applicable.
"""

_ACCEPTABLE_USE = """\
# Acceptable use

CodeTrials is for evaluating and governing AI coding agents on code you are
authorized to test. Do not use it to attack systems you do not own or have
explicit permission to assess.
"""

PROCUREMENT_DOCS: dict[str, str] = {
    "security-overview.md": _SECURITY_OVERVIEW,
    "data-processing-addendum-template.md": _DPA,
    "architecture-overview.md": _ARCHITECTURE,
    "deployment-options.md": _DEPLOYMENT,
    "subprocessors.md": _SUBPROCESSORS,
    "privacy.md": _PRIVACY,
    "terms-template.md": _TERMS,
    "support-policy.md": _SUPPORT,
    "sla-template.md": _SLA,
    "acceptable-use.md": _ACCEPTABLE_USE,
}


def build_procurement_package(out_path: Path) -> Path:
    """Write a procurement package zip with docs, a redaction proof, and a sample.

    The package contains only documentation and a redaction proof — never source
    code, diffs, or secrets.
    """
    from codetrials.security.review import (
        questionnaire_markdown,
        run_redaction_test,
        security_package_markdown,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    redaction = run_redaction_test()
    proof = (
        "Redaction self-test\n"
        f"passed: {redaction.passed}\n"
        f"checks: {', '.join(redaction.checks)}\n"
        "Reproduce with `codetrials security redaction-test`.\n"
    )
    readme = (
        "# CodeTrials procurement package\n\n"
        "Honest buyer-enablement documents for security and procurement review.\n"
        "Nothing here implies certification we do not hold. Templates are starting\n"
        "points for your legal review, not legal advice.\n\n"
        "Contents: security/architecture/deployment/privacy docs, DPA/terms/SLA\n"
        "templates, a vendor questionnaire, a security package, and a redaction\n"
        "proof.\n"
    )
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", readme)
        for name, content in PROCUREMENT_DOCS.items():
            archive.writestr(name, content)
        archive.writestr("security-package.md", security_package_markdown())
        archive.writestr("security-questionnaire.md", questionnaire_markdown())
        archive.writestr("redaction-proof.txt", proof)
    return out_path
