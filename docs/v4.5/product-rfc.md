# CodeTrials v4.5 product RFC

## Thesis

AI-agent vendors face enterprise security reviews that ask agent-specific questions: delegated
authority, tool access, MCP/A2A behavior, code-writing controls, revocation, monitoring, isolation,
prompt-injection handling, reliability, and proof. CodeTrials already generates much of the technical
evidence. v4.5 turns that evidence into continuously current, buyer-verifiable answers.

## North-star demo

1. A fixture questionnaire is imported as source-question categories.
2. Questions normalize to agent-security requirements.
3. Evidence supports some requirements and leaves unsupported gaps visible.
4. A human approves supported answers.
5. A buyer verifies answer evidence records without private inputs.
6. A v4.4 signal makes evidence stale.
7. TrustOps worsens affected answers and emits a signed change summary.
8. The vendor remediates and republishes updated records.

## Guardrails

- Unsupported evidence is never presented as verified.
- LLM drafting, when later added, can improve wording only; deterministic evidence controls status.
- Public artifacts contain anonymous categories, hashes, reason codes, statuses, freshness buckets,
  signatures, labels, limitations, and aggregate metrics only.
- Commercial state remains fixture-led until observed field evidence exists.

