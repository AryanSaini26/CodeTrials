# Launch Kit privacy boundaries

The Launch Kit is source-free by design. It packages summaries and readiness states for buyer
conversation without copying private engineering artifacts into sales documents.

## Allowed in Launch artifacts

- `local_demo`, candidate, or buyer-provided labels.
- Artifact category names.
- Present/missing/warning readiness states.
- Hashes, sizes, and proof verification status.
- Risk buckets and remediation categories.
- Integration categories such as GitHub, CI, MCP, ADR, Trust, Sensor, Gateway, and Red Team.
- Limitations and missing-evidence warnings.

## Forbidden in Launch artifacts

- Source code.
- Raw prompts or completions.
- Raw terminal output.
- Raw diffs.
- Secret values.
- Repo URLs or internal system URLs.
- Person names, emails, or private comments.
- Customer names, customer logos, or unapproved case-study details.
- Hidden test output or exploit details that would expose private systems.

## Redaction posture

Launch should consume already-redacted source-free artifacts where possible. If an input contains a
private-looking value, the Launch workflow should reject it or summarize only the safe category.
Buyer-facing outputs should never contain the matched private value.

## Demo posture

The built-in demo pack uses synthetic `local_demo` data. It is useful for showing workflow shape, not
for claiming buyer outcomes.

## Review checklist

Before sending Launch artifacts externally:

- confirm every generated file is source-free;
- confirm demo labels are not presented as buyer evidence;
- confirm missing evidence is not hidden;
- confirm no revenue, production, compliance, audit, or customer-approval claim has been added.

