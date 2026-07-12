# Agentic Change Assurance

CodeTrials v3.3 defines **Agentic Change Assurance**: a source-free layer for AI-agent-authored
software changes. Existing scanners check code and dependencies; CodeTrials proves whether the
agentic change process has enough trustworthy evidence to approve, review, block, or mark
insufficient.

This is not SAST, SCA, secret scanning, dependency scanning, or an AI code reviewer. CodeTrials does
not replace Snyk, SonarQube, Semgrep, GitHub Advanced Security, CodeQL, Dependabot, GitGuardian, or
manual review. It records their scanner-status buckets as evidence and combines them with agent
telemetry, MCP/tool posture, Gateway decisions, ADR detections, Trust Center evidence, co-active
change risk, policy decisions, and signed proofs.

## Assurance chain

`Agent → Change → Tool/MCP → Scanner Evidence → ADR → Trust → Policy Decision → Proof`

Each node is represented by hashes, categories, buckets, reason codes, proof status, and
`local_demo`/sample labels. Raw source code, raw diffs, prompts, completions, logs, terminal output,
tool responses, file locations, project identifiers, network locators, people, credentials, and
customer data are outside the boundary.

## Outcome states

- `approve_with_evidence`: the source-free evidence is sufficient and low-risk.
- `require_human_review`: the change may be valid, but context or evidence requires review.
- `block_until_fixed`: critical or invalid evidence should stop the change.
- `insufficient_evidence`: required evidence is missing or incomplete.

The recommendation is an assurance decision, not a vulnerability claim and not a certification.
