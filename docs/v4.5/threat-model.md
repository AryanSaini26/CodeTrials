# v4.5 threat model

Primary risks:

- treating unsupported evidence as verified;
- leaking private questionnaire content or raw runtime evidence into public artifacts;
- stale evidence remaining buyer-visible as current;
- fabricated customers, certifications, usage, revenue, or buyer approvals;
- unsafe path traversal or symlink export from managed TrustOps storage;
- LLM drafting changing support status instead of wording only.

Mitigations are deterministic support statuses, privacy checks before persistence, source-free public
schemas, private workspace separation, conservative freshness attenuation, explicit human approvals,
and readiness states that separate technical completion from observed commercial proof.

